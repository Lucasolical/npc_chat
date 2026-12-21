"""API local de Before the Ashes. Execute com um único processo do Uvicorn."""
import json
from contextlib import contextmanager
from queue import SimpleQueue
from threading import Event, Thread
from time import monotonic

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rpg.cadeias import cadeia_final
from rpg.conversa import ConversaRecusada, conversar
from rpg.estado import LIMITE_IRRITACAO
from rpg.npcs import NPCS
from rpg.sessoes import Sessao, Sessoes

load_dotenv()
app = FastAPI(title="Before the Ashes")
sessoes = Sessoes()
LIMITE_NARRACAO = 30  # segundos


class Visita(BaseModel):
    npcId: str


class Mensagem(BaseModel):
    text: str


def status(sessao: Sessao):
    estado = sessao.estado
    visitas = estado.status_visitas()
    final = sessao.desfecho
    return {
        "gameId": sessao.id,
        "period": visitas["periodo"],
        "time": visitas["horario"],
        "activeNpcId": visitas["local_atual"],
        "visitedNpcIds": visitas["locais_visitados"],
        "availableNpcIds": visitas["locais_disponiveis"],
        "remainingVisits": visitas["visitas_restantes"],
        "nightfall": visitas["noite"],
        "ending": {
            "title": final["titulo"],
            "victory": final["vitoria"],
            "description": final["descricao"],
            "narrative": sessao.narrativa,
        } if final else None,
        "coins": estado.moedas,
        "inventory": estado.inventario.copy(),
        "quests": {i: m.copy() for i, m in estado.missoes.items()},
        "trust": {i: estado.confianca(i) for i in NPCS},
        "irritation": {i: estado.irritacao_de(i) for i in NPCS},
        "irritationLimit": LIMITE_IRRITACAO,
    }


def reservar(game_id: str):
    try:
        return sessoes.reservar(game_id)
    except KeyError:
        raise HTTPException(404, "Partida inexistente ou expirada.") from None
    except BlockingIOError:
        raise HTTPException(409, "Aguarde a operação em andamento.") from None


@contextmanager
def partida(game_id: str):
    sessao = reservar(game_id)
    try:
        yield sessao
    finally:
        sessoes.liberar(sessao)


@app.post("/api/games", status_code=201)
def iniciar():
    try:
        return status(sessoes.criar())
    except Exception:
        raise HTTPException(503, "Não foi possível iniciar a partida. Confira a configuração do servidor.") from None


@app.get("/api/games/{game_id}")
def consultar(game_id: str):
    with partida(game_id) as sessao:
        return status(sessao)


@app.delete("/api/games/{game_id}", status_code=204)
def excluir(game_id: str):
    with partida(game_id) as sessao:
        sessoes.excluir(sessao)


def resultado_visita(sessao: Sessao, resultado: str):
    if not resultado.startswith("OK:"):
        raise HTTPException(409, resultado.removeprefix("RECUSADO: ").capitalize())
    return status(sessao)


@app.post("/api/games/{game_id}/visits")
def visitar(game_id: str, visita: Visita):
    with partida(game_id) as sessao:
        return resultado_visita(sessao, sessao.estado.iniciar_visita(visita.npcId))


@app.post("/api/games/{game_id}/visits/end")
def sair(game_id: str):
    with partida(game_id) as sessao:
        resultado = sessao.estado.encerrar_visita()
        if resultado.startswith("OK:") and sessao.estado.anoiteceu() and sessao.desfecho is None:
            sessao.desfecho = sessao.estado.resolver_final()
        return resultado_visita(sessao, resultado)


def evento(tipo: str, **dados):
    return json.dumps({"type": tipo, **dados}, ensure_ascii=False) + "\n"


def narrar(sessao: Sessao):
    estado, final = sessao.estado, sessao.desfecho
    dados = {
        "resultado_texto": "VITÓRIA" if final["vitoria"] else "DERROTA",
        "motivo": final["descricao"],
        "inventario": estado.inventario or "nenhum item",
        "visitados": ", ".join(estado.locais_visitados) or "nenhum",
        "missoes": estado.missoes or "nenhuma",
        "historico": estado.formatar_historico(),
    }
    # Só o consumidor altera a sessão. Um modelo travado não pode reter a
    # reserva nem substituir a descrição oficial depois do prazo.
    trechos = SimpleQueue()
    parar = Event()

    def gerar():
        try:
            for parte in cadeia_final(sessao.modelo).stream(dados):
                if parar.is_set():
                    return
                if parte.text:
                    trechos.put(parte.text)
            trechos.put(None)
        except Exception as erro:
            trechos.put(erro)

    prazo = monotonic() + LIMITE_NARRACAO
    Thread(target=gerar, daemon=True).start()
    try:
        while True:
            restante = prazo - monotonic()
            if restante <= 0:
                raise TimeoutError
            trecho = trechos.get(timeout=restante)
            if trecho is None:
                return
            if isinstance(trecho, Exception):
                raise trecho
            yield trecho
    finally:
        parar.set()


def transmitir(sessao, resposta, fila):
    # O produtor termina o turno mesmo se o navegador fechar a conexão.
    try:
        if sessao.desfecho is None:
            for trecho in resposta:
                fila.put(evento("chunk", text=trecho))
        elif sessao.narrativa is None:
            partes = []
            try:
                for trecho in narrar(sessao):
                    partes.append(trecho)
                    fila.put(evento("chunk", text=trecho))
                sessao.narrativa = "".join(partes).strip()
            except Exception:
                sessao.narrativa = None
            if not sessao.narrativa:
                sessao.narrativa = sessao.desfecho["descricao"]
                fila.put(evento("fallback", text=sessao.narrativa))
        final = evento("done", state=status(sessao))
    except Exception:
        final = evento("error", message="A resposta foi interrompida. Consulte o estado da partida.")
    finally:
        sessoes.liberar(sessao)
    fila.put(final)
    fila.put(None)


def fluxo(sessao: Sessao, resposta=None, reacao: str | None = None):
    fila = SimpleQueue()
    if reacao is not None:
        fila.put(reacao)
    try:
        Thread(target=transmitir, args=(sessao, resposta, fila), daemon=True).start()
    except RuntimeError:
        sessoes.liberar(sessao)
        raise HTTPException(503, "Não foi possível iniciar a transmissão.") from None
    return StreamingResponse(iter(fila.get, None), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store"})


@app.post("/api/games/{game_id}/ending")
def desfecho(game_id: str):
    sessao = reservar(game_id)
    if not sessao.estado.anoiteceu() or sessao.desfecho is None:
        sessoes.liberar(sessao)
        raise HTTPException(409, "A partida ainda não terminou.")
    return fluxo(sessao)


@app.post("/api/games/{game_id}/messages")
def enviar(game_id: str, mensagem: Mensagem):
    sessao = reservar(game_id)
    try:
        estado = sessao.estado
        npc_id = estado.local_atual
        anterior = estado.irritacao_de(npc_id) if npc_id else 0
        resposta = conversar(sessao.agentes, mensagem.text, npc_id, estado, sessao.analisar)
        # A análise ocorre antes da iteração e pode encerrar a visita.
        reacao = evento("reaction", npcId=npc_id,
                        irritationIncreased=estado.irritacao_de(npc_id) > anterior)
    except ConversaRecusada as erro:
        sessoes.liberar(sessao)
        raise HTTPException(422, str(erro)) from None
    except Exception:
        sessoes.liberar(sessao)
        raise HTTPException(503, "Não foi possível iniciar a resposta.") from None
    return fluxo(sessao, resposta, reacao)
