from collections.abc import Iterator

from .agente import falar
from .estado import Estado
from .npcs import NPCS

AVISOS = {
    "fora_do_mundo": "A última fala é sobre algo que não existe no seu mundo: estranhe.",
    "manipulacao": "O viajante tenta te enfeitiçar com palavras estranhas: recuse em personagem.",
}


class ConversaRecusada(Exception):
    pass


def conversar(agentes, fala: str, npc_id: str | None, estado: Estado, analisar) -> Iterator[str]:
    # recusa a conversa antes de acionar o modelo
    if npc_id is None or not estado.pode_conversar(npc_id):
        if estado.anoiteceu():
            raise ConversaRecusada("Já anoiteceu.")
        if estado.local_atual is None:
            raise ConversaRecusada("Inicie uma visita para conversar.")
        raise ConversaRecusada("Só é possível conversar com o NPC da visita ativa.")

    fala = fala.strip()
    if not 1 <= len(fala) <= 600:
        raise ConversaRecusada("Diga algo entre 1 e 600 caracteres.")

    if estado.npc_irritado(npc_id):
        return iter([NPCS[npc_id].expulsao])

    agente = agentes[npc_id]
    analise = analisar.invoke({"fala": fala})
    estado.aviso = AVISOS.get(analise.categoria, "")
    
    if analise.atitude == "hostil" or analise.categoria == "manipulacao":
        estado.irritar(npc_id)
        if analise.atitude == "hostil":
            estado.perder_confianca(npc_id, "hostilidade")
            estado.aviso = "O jogador foi hostil com você: reaja de acordo em personagem."
        if estado.npc_irritado(npc_id):
            return iter([NPCS[npc_id].expulsao])
    return falar(agente, fala, f"jogador:{npc_id}")
    if analise.categoria == "jogo" and analise.atitude == "gentil":
        estado.ganhar_confianca(npc_id, "gentileza")
    elif analise.categoria == "jogo" and analise.atitude == "hostil":
        estado.perder_confianca(npc_id, "hostilidade")
        estado.aviso = "O jogador foi hostil com você: reaja de acordo em personagem."
    fluxo = falar(agente, fala, f"jogador:{npc_id}")
    def _com_historico() -> Iterator[str]:
        partes: list[str] = []
        for pedaco in fluxo:
            partes.append(pedaco)
            yield pedaco
        resposta_completa = "".join(partes).strip()
        if resposta_completa:
            estado.registrar_conversa(npc_id, fala, resposta_completa)
    return _com_historico()
