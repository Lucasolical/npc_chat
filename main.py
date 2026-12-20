import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from rpg.agente import criar_npc
from rpg.cadeias import cadeia_analise
from rpg.conversa import ConversaRecusada, conversar
from rpg.decisao import avaliar_e_registrar_conversa, avaliar_resultado_batalha
from rpg.estado import Estado
from rpg.npcs import NPCS


def mostrar_tempo(visitas: dict):
    print(f"Horário: {visitas['horario']} | Período: {visitas['periodo']} | "
          f"Visitas restantes: {visitas['visitas_restantes']}")


def mostrar_status(estado: Estado):
    visitas = estado.status_visitas()
    mostrar_tempo(visitas)
    atual = visitas["local_atual"]
    if atual is None:
        print("Sem visita ativa.")
    else:
        print(f"Visita: {NPCS[atual].nome} | Confiança: {estado.confianca(atual)}")
    print(f"Visitados: {', '.join(visitas['locais_visitados']) or 'nenhum'} | "
          f"Disponíveis: {', '.join(visitas['locais_disponiveis']) or 'nenhum'}")
    print(f"Moedas: {estado.moedas} | Itens: {estado.inventario} | Missões: {estado.missoes}")


def deixar(estado: Estado, modelo=None, historicos=None, confirmar=True, exigir_conversa=False):
    if estado.local_atual is None:
        print("Não há visita ativa.")
        return

    npc_id = estado.local_atual
    historico = historicos.get(npc_id, []) if historicos is not None else []
    if exigir_conversa and not historico:
        print("Converse com o NPC antes de avançar.")
        return

    if confirmar:
        try:
            resposta = input("Não será possível retornar a este local. Sair da visita? [s/N] ")
        except (EOFError, KeyboardInterrupt):
            resposta = ""
        if resposta.strip().lower() not in ("s", "sim"):
            print("Saída cancelada.")
            return

    horario = estado.periodo_atual()
    registro = estado.conversas.get(horario)
    if historico and registro is None:
        if modelo is None:
            print("[Falha ao avaliar a conversa: modelo não configurado.]")
            return
        try:
            registro = avaliar_e_registrar_conversa(
                modelo, estado, horario, npc_id, historico.copy()
            )
        except Exception as erro:
            print(
                f"\n[Falha ao avaliar a conversa: "
                f"{type(erro).__name__}: {erro}. Tente de novo.]"
            )
            return
    elif registro is not None and registro.npc_id != npc_id:
        print(f"[Falha ao avaliar a conversa: já há um registro para {horario}.]")
        return

    resultado_batalha = None
    if estado.visitas_restantes() == 1:
        if modelo is None:
            print("[Falha ao avaliar a batalha: modelo não configurado.]")
            return
        try:
            resultado_batalha = avaliar_resultado_batalha(modelo, estado)
        except Exception as erro:
            print(
                f"\n[Falha ao avaliar a batalha: "
                f"{type(erro).__name__}: {erro}. Tente de novo.]"
            )
            return

    resultado = estado.encerrar_visita()
    print(resultado)
    if resultado.startswith("OK:"):
        if historicos is not None:
            historicos[npc_id].clear()
        visitas = estado.status_visitas()
        mostrar_tempo(visitas)
        if visitas["noite"]:
            print("A noite chegou. O dragão se aproxima!")
        if registro is not None:
            npc = NPCS[npc_id]
            print(
                f"{npc.nome} aceitou ajudar."
                if registro.convencido
                else f"{npc.nome} não foi convencido."
            )
        if resultado_batalha is not None:
            print(f"Resultado da batalha: {resultado_batalha.resultado}.")


def main():
    load_dotenv()
    modelo = init_chat_model(os.environ["MODELO"], temperature=0.3)
    estado, memoria = Estado(), InMemorySaver()
    agentes = {i: criar_npc(n, estado, modelo, memoria) for i, n in NPCS.items()}
    analisar = cadeia_analise(modelo)
    historico_atual = {npc_id: [] for npc_id in NPCS}
    print(f"Comandos: /npc {'|'.join(NPCS)}, /locais, /deixar, /avancar, /status, /sair")

    while True:
        atual = estado.local_atual
        try:
            fala = input(f"\nVocê -> {NPCS[atual].nome}: " if atual else "\nVocê: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if fala == "/sair":
            break
        if fala == "/status":
            mostrar_status(estado)
        elif fala == "/locais":
            locais = estado.locais_disponiveis()
            if not locais:
                print("Nenhum local disponível.")
            for npc_id in locais:
                npc = NPCS[npc_id]
                print(f"/npc {npc_id} — {npc.nome}, {npc.papel}")
        elif fala == "/npc" or fala.startswith("/npc "):
            print(estado.iniciar_visita(fala.removeprefix("/npc").strip().lower()))
        elif fala == "/deixar":
            deixar(estado, modelo, historico_atual)
        elif fala == "/avancar":
            deixar(
                estado, modelo, historico_atual,
                confirmar=False, exigir_conversa=True,
            )
        elif fala.startswith("/"):
            print("Comando desconhecido.")
        elif not fala or len(fala) > 600:
            print("Diga algo entre 1 e 600 caracteres.")
        else:
            try:
                resposta = conversar(agentes, fala, atual, estado, analisar)
                print(f"{NPCS[atual].nome}: ", end="", flush=True)
                falou = False
                resposta_npc = []
                for texto in resposta:
                    print(texto, end="", flush=True)
                    falou = True
                    resposta_npc.append(texto)
                historico_atual[atual].extend((
                    f"Jogador: {fala}",
                    f"{NPCS[atual].nome}: {''.join(resposta_npc)}",
                ))
                print("" if falou else "*fica em silêncio* (tente reformular)")
            except ConversaRecusada as erro:
                print(f"RECUSADO: {erro}")
            except Exception as erro:
                print(f"\n[A magia falhou: {type(erro).__name__}: {erro}. Tente de novo.]")


if __name__ == "__main__":
    main()
