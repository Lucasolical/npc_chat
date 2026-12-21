from copy import deepcopy
from unittest.mock import Mock, call

import pytest
from langchain_core.messages import AIMessageChunk

from rpg.cadeias import Analise
from rpg.conversa import AVISOS, ConversaRecusada, conversar
from rpg.estado import LIMITE_IRRITACAO, Estado
from rpg.npcs import NPCS


@pytest.mark.parametrize(
    "atual, destino, fala, noite",
    [
        pytest.param(None, "bruno", "Oi", False, id="sem-visita"),
        pytest.param("bruno", "lyra", "Oi", False, id="outro-npc"),
        pytest.param(None, "bruno", "Oi", True, id="noite"),
        pytest.param("bruno", "inexistente", "Oi", False, id="npc-inexistente"),
        pytest.param("bruno", "bruno", "", False, id="vazia"),
        pytest.param("bruno", "bruno", "   ", False, id="espacos"),
        pytest.param("bruno", "bruno", "a" * 601, False, id="acima-do-limite"),
    ],
)
def test_recusa_preserva_estado_sem_acionar_ia(atual, destino, fala, noite):
    e = Estado(local_atual=atual, aviso="aviso anterior")
    if noite:
        for npc_id in ("bruno", "lyra", "aldric"):
            e.iniciar_visita(npc_id)
            e.encerrar_visita()
        assert e.anoiteceu()

    # a trava não pode ser copiada e fica fora da cópia dos dados da partida
    antes = deepcopy(e, {id(e.trava): e.trava})
    analisar = Mock()
    agentes = {npc_id: Mock() for npc_id in NPCS}

    with pytest.raises(ConversaRecusada):
        list(conversar(agentes, fala, destino, e, analisar))

    analisar.invoke.assert_not_called()
    for agente in agentes.values():
        agente.stream.assert_not_called()
    assert e == antes


def test_mensagens_preservam_visita_e_memoria_do_npc():
    e = Estado()
    e.iniciar_visita("lyra")
    antes = e.status_visitas()
    analisar = Mock()
    analisar.invoke.return_value = Analise(categoria="jogo", atitude="neutra")
    agentes = {npc_id: Mock() for npc_id in NPCS}
    agentes["lyra"].stream.return_value = [
        (AIMessageChunk(content="Olá"), {"langgraph_node": "model"}),
        (AIMessageChunk(content="!"), {"langgraph_node": "model"}),
    ]

    falas = ["Oi", "a" * 600]
    for fala in falas:
        assert list(conversar(agentes, fala, "lyra", e, analisar)) == ["Olá", "!"]
        assert e.status_visitas() == antes

    assert analisar.invoke.call_args_list == [call({"fala": fala}) for fala in falas]
    assert agentes["lyra"].stream.call_count == len(falas)
    for chamada in agentes["lyra"].stream.call_args_list:
        assert chamada.args[1]["configurable"]["thread_id"] == "jogador:lyra"
    agentes["bruno"].stream.assert_not_called()


def test_gentileza_e_hostilidade_afetam_confianca():
    e = Estado()
    e.iniciar_visita("bruno")
    agente = Mock()
    agente.stream.return_value = []
    analisar = Mock()
    analisar.invoke.side_effect = [
        Analise(categoria="jogo", atitude="gentil"),
        Analise(categoria="jogo", atitude="hostil"),
    ]

    list(conversar({"bruno": agente}, "Obrigado", "bruno", e, analisar))
    assert e.confianca("bruno") == 1
    list(conversar({"bruno": agente}, "Seu tolo", "bruno", e, analisar))
    assert e.confianca("bruno") == 0
    assert "hostil" in e.aviso


@pytest.mark.parametrize("categoria", ["fora_do_mundo", "manipulacao"])
def test_fala_neutra_limpa_aviso_anterior(categoria):
    e = Estado()
    e.iniciar_visita("bruno")
    agente = Mock()
    agente.stream.return_value = []
    analisar = Mock()
    analisar.invoke.side_effect = [
        Analise(categoria=categoria, atitude="neutra"),
        Analise(categoria="jogo", atitude="neutra"),
    ]

    list(conversar({"bruno": agente}, "Oi", "bruno", e, analisar))
    assert e.aviso == AVISOS[categoria]
    list(conversar({"bruno": agente}, "Bom dia", "bruno", e, analisar))
    assert e.aviso == ""


def test_irritacao_extrema_expulsa_jogador_sem_voltar_a_conversar():
    e = Estado()
    e.iniciar_visita("bruno")
    agente = Mock()
    agente.stream.return_value = [
        (AIMessageChunk(content="Cuidado com o que diz."), {"langgraph_node": "model"}),
    ]
    analisar = Mock()
    analisar.invoke.return_value = Analise(categoria="jogo", atitude="hostil")

    for _ in range(LIMITE_IRRITACAO - 1):
        assert list(conversar({"bruno": agente}, "Seu inútil", "bruno", e, analisar)) == [
            "Cuidado com o que diz."
        ]

    # na última fala hostil, o NPC expulsa imediatamente sem acionar o agente
    assert list(conversar({"bruno": agente}, "Chega!", "bruno", e, analisar)) == [
        NPCS["bruno"].expulsao
    ]
    assert e.npc_irritado("bruno")

    # nas tentativas seguintes, nem analisa mais nem chama o agente
    analisar.invoke.return_value = Analise(categoria="jogo", atitude="gentil")
    assert list(conversar({"bruno": agente}, "Desculpa, amigo", "bruno", e, analisar)) == [
        NPCS["bruno"].expulsao
    ]
    assert analisar.invoke.call_count == LIMITE_IRRITACAO
    assert agente.stream.call_count == LIMITE_IRRITACAO - 1
