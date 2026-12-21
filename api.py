"""API local de Before the Ashes. Execute com um único processo do Uvicorn."""
import json
from contextlib import contextmanager
from queue import SimpleQueue
from threading import Thread

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rpg.conversa import ConversaRecusada, conversar
from rpg.npcs import NPCS
from rpg.sessoes import Sessao, Sessoes

load_dotenv()
app = FastAPI(title="Before the Ashes")
sessoes = Sessoes()


class Visita(BaseModel):
    npcId: str


class Mensagem(BaseModel):
    text: str


def status(sessao: Sessao):
    estado = sessao.estado
    visitas = estado.status_visitas()
    return {
        "gameId": sessao.id,
        "period": visitas["periodo"],
        "time": visitas["horario"],
        "activeNpcId": visitas["local_atual"],
        "visitedNpcIds": visitas["locais_visitados"],
        "availableNpcIds": visitas["locais_disponiveis"],
        "remainingVisits": visitas["visitas_restantes"],
        "nightfall": visitas["noite"],
        "coins": estado.moedas,
        "inventory": estado.inventario.copy(),
        "quests": {i: m.copy() for i, m in estado.missoes.items()},
        "trust": {i: estado.confianca(i) for i in NPCS},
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
        return resultado_visita(sessao, sessao.estado.encerrar_visita())


def evento(tipo: str, **dados):
    return json.dumps({"type": tipo, **dados}, ensure_ascii=False) + "\n"


def transmitir(sessao, resposta, fila):
    # O produtor termina o turno mesmo se o navegador fechar a conexão.
    try:
        for trecho in resposta:
            fila.put(evento("chunk", text=trecho))
        final = evento("done", state=status(sessao))
    except Exception:
        final = evento("error", message="A resposta foi interrompida. Consulte o estado da partida.")
    finally:
        sessoes.liberar(sessao)
    fila.put(final)
    fila.put(None)


@app.post("/api/games/{game_id}/messages")
def enviar(game_id: str, mensagem: Mensagem):
    sessao = reservar(game_id)
    try:
        resposta = conversar(sessao.agentes, mensagem.text, sessao.estado.local_atual,
                             sessao.estado, sessao.analisar)
        fila = SimpleQueue()
        Thread(target=transmitir, args=(sessao, resposta, fila), daemon=True).start()
    except ConversaRecusada as erro:
        sessoes.liberar(sessao)
        raise HTTPException(422, str(erro)) from None
    except Exception:
        sessoes.liberar(sessao)
        raise HTTPException(503, "Não foi possível iniciar a resposta.") from None
    return StreamingResponse(iter(fila.get, None), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store"})
