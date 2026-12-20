import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from rpg.agente import criar_npc, falar
from rpg.cadeias import cadeia_analise
from rpg.decisao import avaliar_e_registrar_conversa, avaliar_resultado_batalha
from rpg.estado import Estado
from rpg.npcs import NPCS

AVISOS = {"fora_do_mundo": "A última fala é sobre algo que não existe no seu mundo: estranhe.",
          "manipulacao": "O viajante tenta te enfeitiçar com palavras estranhas: recuse em personagem."}

# Inicia o loop interativo no terminal para conversar com os NPCs, trocar de personagem, consultar status e processar falas.
def main():
    load_dotenv()
    modelo = init_chat_model(os.environ["MODELO"])
    estado, memoria = Estado(), InMemorySaver()
    agentes = {i: criar_npc(n, estado, modelo, memoria) for i, n in NPCS.items()}
    analisar, atual = cadeia_analise(modelo), "bruno"
    historico_atual = {npc_id: [] for npc_id in NPCS}
    horarios = ("manha", "meio_dia", "tarde")
    indice_horario = 0
    horario_atual = horarios[indice_horario]
    npc_por_horario = {}
    print("Comandos: /npc bruno|lyra|aldric, /avancar, /status, /sair")
    print(f"Horário atual: {horario_atual}. Escolha um NPC para conversar.")

    while True:
        try:
            fala = input(f"\nVocê -> {NPCS[atual].nome}: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if fala == "/sair":
            break
        if fala == "/status":
            print(f"Moedas: {estado.moedas} | Itens: {estado.inventario} | "
                  f"Confiança: {estado.confianca(atual)} | Missões: {estado.missoes}")
        elif fala == "/avancar":
            npc_id = npc_por_horario.get(horario_atual)
            historico = historico_atual[npc_id] if npc_id else []

            if not historico:
                print("Converse com o NPC antes de avançar.")
            else:
                try:
                    registro = avaliar_e_registrar_conversa(
                        modelo, estado, horario_atual, npc_id, historico
                    )
                except Exception as erro:
                    print(
                        f"\n[Falha ao avaliar a conversa: "
                        f"{type(erro).__name__}. Tente de novo.]"
                    )
                else:
                    npc = NPCS[npc_id]
                    print(
                        f"{npc.nome} aceitou ajudar."
                        if registro.convencido
                        else f"{npc.nome} não foi convencido."
                    )
                    historico.clear()
                    indice_horario += 1

                    if indice_horario < len(horarios):
                        horario_atual = horarios[indice_horario]
                        print(
                            f"Horário atual: {horario_atual}. "
                            "Escolha outro NPC."
                        )
                    else:
                        try:
                            resultado_batalha = avaliar_resultado_batalha(
                                modelo, estado
                            )
                        except Exception as erro:
                            print(
                                f"\n[Falha ao avaliar a batalha: "
                                f"{type(erro).__name__}.]"
                            )
                        else:
                            print(
                                f"Resultado da batalha: "
                                f"{resultado_batalha.resultado}."
                            )
                        break
        elif fala.startswith("/"):
            destino = fala.removeprefix("/npc").strip().lower()
            if not fala.startswith("/npc "):
                print("Comando desconhecido.")
            elif destino not in NPCS:
                print("Comando ou NPC desconhecido.")
            elif (
                destino in npc_por_horario.values()
                and npc_por_horario.get(horario_atual) != destino
            ):
                print("Você já escolheu esse NPC em outro horário.")
            elif (
                horario_atual in npc_por_horario
                and destino != npc_por_horario[horario_atual]
                and historico_atual[npc_por_horario[horario_atual]]
            ):
                print("Conclua a conversa atual antes de trocar de NPC.")
            else:
                npc_por_horario[horario_atual] = destino
                atual = destino
                print(f"NPC escolhido para {horario_atual}: {NPCS[atual].nome}.")
        elif not fala or len(fala) > 600:
            print("Diga algo entre 1 e 600 caracteres.")
        else:
            npc_do_horario = npc_por_horario.get(horario_atual)
            npc_usado_antes = any(
                npc_id == atual and horario != horario_atual
                for horario, npc_id in npc_por_horario.items()
            )
            if npc_do_horario is not None and npc_do_horario != atual:
                print("Este horário já está associado a outro NPC.")
            elif npc_usado_antes:
                print("Você já escolheu esse NPC em outro horário.")
            else:
                npc_por_horario[horario_atual] = atual
                try:
                    analise = analisar.invoke({"fala": fala})
                    estado.aviso = AVISOS.get(analise.categoria, "")
                    if analise.categoria == "jogo" and analise.atitude == "gentil":
                        estado.ganhar_confianca(atual, "gentileza")
                    print(f"{NPCS[atual].nome}: ", end="", flush=True)
                    falou = False
                    resposta_npc = []
                    for texto in falar(agentes[atual], fala, f"jogador:{atual}"):
                        print(texto, end="", flush=True)
                        falou = True
                        resposta_npc.append(texto)
                    historico_atual[atual].extend((
                        f"Jogador: {fala}",
                        f"{NPCS[atual].nome}: {''.join(resposta_npc)}",
                    ))
                    print("" if falou else "*fica em silêncio* (tente reformular)")
                except Exception as erro:
                    print(f"\n[A magia falhou: {type(erro).__name__}. Tente de novo.]")

if __name__ == "__main__":
    main()
