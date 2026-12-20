import json
from copy import deepcopy
from dataclasses import replace

import pytest

from rpg.estado import Estado
from rpg.npcs import NPCS


def visitar(e, npc_id):
    assert e.iniciar_visita(npc_id).startswith("OK:")
    assert e.encerrar_visita().startswith("OK:")


def test_estado_inicial():
    e = Estado()
    assert e.local_atual is None
    assert e.locais_visitados == []
    assert set(e.locais_disponiveis()) == set(NPCS)
    assert e.status_visitas()["visitas_encerradas"] == 0


def test_entrada_nao_avanca_tempo():
    e = Estado()
    assert e.iniciar_visita("bruno").startswith("OK:")
    assert e.local_atual == "bruno"
    assert e.locais_visitados == []
    assert e.horario_atual() == "08:00"
    assert e.periodo_atual() == "manha"
    assert e.visitas_restantes() == 3
    assert e.locais_disponiveis() == []


def test_recusa_local_inexistente():
    e = Estado()
    antes = e.status_visitas()
    assert e.iniciar_visita("inexistente").startswith("RECUSADO:")
    assert e.status_visitas() == antes


@pytest.mark.parametrize("npc_id", ["bruno", "lyra"])
def test_bloqueia_visitas_simultaneas(npc_id):
    e = Estado()
    assert e.iniciar_visita("bruno").startswith("OK:")
    antes = e.status_visitas()
    assert e.iniciar_visita(npc_id).startswith("RECUSADO:")
    assert e.status_visitas() == antes


def test_encerramento_impede_retorno():
    e = Estado()
    visitar(e, "bruno")
    assert e.local_atual is None
    assert e.locais_visitados == ["bruno"]
    assert set(e.locais_disponiveis()) == set(NPCS) - {"bruno"}
    antes = e.status_visitas()
    assert e.iniciar_visita("bruno").startswith("RECUSADO:")
    assert e.status_visitas() == antes


@pytest.mark.parametrize("ja_visitou", [False, True])
def test_encerramento_invalido_nao_avanca_tempo(ja_visitou):
    e = Estado()
    if ja_visitou:
        visitar(e, "bruno")
    antes = e.status_visitas()
    assert e.encerrar_visita().startswith("RECUSADO:")
    assert e.status_visitas() == antes


@pytest.mark.parametrize(
    "encerradas, periodo, horario, restantes, noite",
    [
        (0, "manha", "08:00", 3, False),
        (1, "meio_dia", "12:00", 2, False),
        (2, "tarde", "16:00", 1, False),
        (3, "noite", "20:00", 0, True),
    ],
)
def test_progressao_temporal(encerradas, periodo, horario, restantes, noite):
    e = Estado()
    for npc_id in ("bruno", "lyra", "aldric")[:encerradas]:
        visitar(e, npc_id)
    assert e.periodo_atual() == periodo
    assert e.horario_atual() == horario
    assert e.visitas_restantes() == restantes
    assert e.anoiteceu() is noite


def test_noite_bloqueia_local_inedito_e_conversas(monkeypatch):
    e = Estado()
    # um quarto local inédito isola o bloqueio noturno da proibição de retorno
    extra = replace(NPCS["bruno"], id="extra", nome="Extra")
    monkeypatch.setitem(NPCS, extra.id, extra)
    visitar(e, "bruno")
    visitar(e, "lyra")
    assert extra.id in e.locais_disponiveis()
    assert Estado().iniciar_visita(extra.id).startswith("OK:")

    visitar(e, "aldric")
    assert e.anoiteceu()
    assert extra.id not in e.locais_visitados
    assert e.locais_disponiveis() == []
    antes = e.status_visitas()
    assert e.iniciar_visita(extra.id).startswith("RECUSADO:")
    assert e.status_visitas() == antes
    assert all(not e.pode_conversar(npc_id) for npc_id in NPCS)


def test_conversa_apenas_com_npc_atual():
    e = Estado()
    assert not e.pode_conversar("bruno")
    assert e.iniciar_visita("bruno").startswith("OK:")
    assert e.pode_conversar("bruno")
    assert not e.pode_conversar("lyra")
    assert e.encerrar_visita().startswith("OK:")
    assert not e.pode_conversar("bruno")


def test_status_serializavel_sem_alterar_estado():
    e = Estado()
    visitar(e, "bruno")
    assert e.iniciar_visita("lyra").startswith("OK:")
    esperado = {
        "periodo": "meio_dia",
        "horario": "12:00",
        "local_atual": "lyra",
        "locais_visitados": ["bruno"],
        "locais_disponiveis": [],
        "visitas_encerradas": 1,
        "visitas_restantes": 2,
        "noite": False,
    }
    for _ in range(3):
        assert e.status_visitas() == esperado
        assert e.pode_conversar("lyra")
        assert e.horario_atual() == "12:00"
        assert e.visitas_restantes() == 2
    assert json.loads(json.dumps(e.status_visitas())) == esperado


def test_status_protege_historico():
    e = Estado()
    visitar(e, "bruno")
    e.status_visitas()["locais_visitados"].clear()
    assert e.locais_visitados == ["bruno"]


def test_partidas_independentes():
    primeira = Estado()
    segunda = Estado()
    inicial = segunda.status_visitas()
    visitar(primeira, "bruno")
    assert segunda.status_visitas() == inicial


def test_encerramento_preserva_recursos_e_missao():
    e = Estado()
    npc = NPCS["bruno"]
    assert e.iniciar_visita(npc.id).startswith("OK:")
    assert e.comprar(npc, "cerveja", 1).startswith("OK:")
    e.missoes["m1"] = {"npc": npc.id, "titulo": "Barris", "aceita": False}
    assert e.aceitar(npc, "m1").startswith("OK:")

    moedas = e.moedas
    inventario = e.inventario.copy()
    estoque = e.estoque.copy()
    confianca = e.confianca(npc.id)
    eventos = e.eventos.copy()
    # uma cópia rasa compartilharia os dicionários de cada missão
    missoes = deepcopy(e.missoes)

    assert e.encerrar_visita().startswith("OK:")
    assert e.moedas == moedas
    assert e.inventario == inventario
    assert e.estoque == estoque
    assert e.confianca(npc.id) == confianca
    assert e.eventos == eventos
    assert e.missoes == missoes
