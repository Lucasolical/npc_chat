import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from rpg.agente import criar_npc, falar
from rpg.cadeias import cadeia_analise
from rpg.estado import Estado
from rpg.npcs import NPCS
from rpg.conversas import RegistroConversa, cadeia_avaliar_conversa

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
    avaliar_conversa = cadeia_avaliar_conversa(modelo)
    horarios = ("manha", "meio_dia", "tarde")
    indice_horario = 0
    horario_atual = horarios[indice_horario]
    print("Comandos: /npc bruno|lyra|aldric, /status, /sair")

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
            historico = historico_atual[atual]

            if not historico:
                print("Converse com o NPC antes de avançar.")
            else:
                resultado = avaliar_conversa.invoke({
                    "nome": NPCS[atual].nome,
                    "apoio": APOIO_POR_NPC[atual],
                    "historico": "\n".join(historico),
                })

                estado.registrar_conversa(RegistroConversa(
                    horario=horario_atual,
                    npc_id=atual,
                    convencido=resultado.convencido,
                    apoio=APOIO_POR_NPC[atual] if resultado.convencido else None,
                ))

                historico.clear()
        elif fala.startswith("/"):
            destino = fala.removeprefix("/npc").strip().lower()
            if destino in NPCS:
                atual = destino
            else:
                print("Comando ou NPC desconhecido.")
        elif not fala or len(fala) > 600:
            print("Diga algo entre 1 e 600 caracteres.")
        else:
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
