import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from rpg.agente import criar_npc
from rpg.cadeias import cadeia_analise, cadeia_final
from rpg.conversa import ConversaRecusada, conversar
from rpg.estado import LIMITE_IRRITACAO, Estado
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
        print(
            f"Visita: {NPCS[atual].nome} | Confiança: {estado.confianca(atual)} | "
            f"Irritação: {estado.irritacao_de(atual)}/{LIMITE_IRRITACAO}"
        )
    print(f"Visitados: {', '.join(visitas['locais_visitados']) or 'nenhum'} | "
          f"Disponíveis: {', '.join(visitas['locais_disponiveis']) or 'nenhum'}")
    print(f"Moedas: {estado.moedas} | Itens: {estado.inventario} | Missões: {estado.missoes}")


def deixar(estado: Estado, modelo=None) -> bool:
    if estado.local_atual is None:
        print("Não há visita ativa.")
        return
    try:
        resposta = input("Não será possível retornar a este local. Sair da visita? [s/N] ")
    except (EOFError, KeyboardInterrupt):
        resposta = ""
    if resposta.strip().lower() not in ("s", "sim"):
        print("Saída cancelada.")
        return

    resultado = estado.encerrar_visita()
    print(resultado)
    if resultado.startswith("OK:"):
        visitas = estado.status_visitas()
        mostrar_tempo(visitas)
        if visitas["noite"]:
            desfecho = estado.resolver_final()
            print(f"\n=== A NOITE CHEGOU: {desfecho['titulo']} ===")
            if modelo is not None:
                try:
                    narrador = cadeia_final(modelo)
                    fluxo = narrador.stream({
                        "resultado_texto": "VITÓRIA" if desfecho["vitoria"] else "DERROTA",
                        "motivo": desfecho["descricao"],
                        "inventario": estado.inventario or "nenhum item",
                        "visitados": ", ".join(visitas["locais_visitados"]) or "nenhum",
                        "missoes": estado.missoes or "nenhuma",
                        "historico": estado.formatar_historico(),
                    })
                    for chunk in fluxo:
                        if chunk.text:
                            print(chunk.text, end="", flush=True)
                    print()
                except Exception:
                    print(desfecho["descricao"])
                print("\n>>> VITÓRIA!" if desfecho["vitoria"] else "\n>>> DERROTA!")
                return True


# Inicia o loop interativo no terminal para conversar com os NPCs, trocar de personagem, consultar status e processar falas.
def main():
    load_dotenv()
    modelo = init_chat_model(os.environ["MODELO"], temperature=0.3)
    estado, memoria = Estado(), InMemorySaver()
    agentes = {i: criar_npc(n, estado, modelo, memoria) for i, n in NPCS.items()}
    analisar, atual = cadeia_analise(modelo), "bruno"
    print("Comandos: /npc bruno|lyra|aldric|silas|lanser, /status, /sair")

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
            if deixar(estado, modelo):
                break
        elif fala.startswith("/"):
            print("Comando desconhecido.")
        else:
            try:
                resposta = conversar(agentes, fala, atual, estado, analisar)
                print(f"{NPCS[atual].nome}: ", end="", flush=True)
                falou = False
                for texto in resposta:
                    print(texto, end="", flush=True)
                    falou = True
                print("" if falou else "*fica em silêncio* (tente reformular)")
            except ConversaRecusada as erro:
                print(f"RECUSADO: {erro}")
            except Exception as erro:
                print(f"\n[A magia falhou: {type(erro).__name__}. Tente de novo.]")


if __name__ == "__main__":
    main()
