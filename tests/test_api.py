import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessageChunk

import api
from rpg import sessoes
from rpg.cadeias import Analise
from rpg.npcs import NPCS


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "sessoes", sessoes.Sessoes())
    monkeypatch.setenv("MODELO", "teste")
    monkeypatch.setattr(sessoes, "init_chat_model", Mock())
    analise = Mock()
    analise.invoke.return_value = Analise(categoria="jogo", atitude="neutra")
    monkeypatch.setattr(sessoes, "cadeia_analise", lambda modelo: analise)

    def criar(npc, estado, modelo, memoria):
        agente = Mock(memoria=memoria)
        agente.stream.return_value = [trecho("Ação"), trecho("\n2")]
        return agente

    monkeypatch.setattr(sessoes, "criar_npc", criar)
    with TestClient(api.app) as http:
        yield http


def trecho(texto):
    return AIMessageChunk(content=texto), {"langgraph_node": "model"}


def criar(client):
    r = client.post("/api/games")
    assert r.status_code == 201
    return "/api/games/" + r.json()["gameId"]


def visitar(client, url, npc="bruno"):
    return client.post(url + "/visits", json={"npcId": npc})


def enviar(client, url, texto="teste"):
    return client.post(url + "/messages", json={"text": texto})


def eventos(resposta):
    assert resposta.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(linha) for linha in resposta.iter_lines()]


def test_isolamento_e_memoria(client):
    a, b = criar(client), criar(client)
    assert a != b
    assert visitar(client, a).json()["activeNpcId"] == "bruno"
    assert client.get(b).json()["activeNpcId"] is None
    with api.partida(a.split("/")[-1]) as primeira, api.partida(b.split("/")[-1]) as segunda:
        agente = primeira.agentes["bruno"]
        assert agente.memoria is not segunda.agentes["bruno"].memoria
    for _ in range(2):
        dados = eventos(enviar(client, a, "x" * 600))
        assert [e["type"] for e in dados] == ["chunk", "chunk", "done"]
        assert dados[0]["text"] + dados[1]["text"] == "Ação\n2"
        assert dados[-1]["state"] == client.get(a).json()
    assert agente.stream.call_count == 2
    assert client.delete(a).status_code == 204
    assert client.get(a).status_code == 404
    with api.partida(b.split("/")[-1]) as segunda:
        assert segunda.estado.local_atual is None
    segunda.ultimo_uso -= 3601
    assert client.get(b).status_code == 404


def test_visitas(client):
    url = criar(client)
    assert set(client.get(url).json()["availableNpcIds"]) == set(NPCS)
    assert enviar(client, url).status_code == 422
    assert visitar(client, url, "inexistente").status_code == 409
    assert client.post(url + "/visits/end").status_code == 409
    for i, npc in enumerate(["lanser", "silas", "aldric"]):
        assert visitar(client, url, npc).json()["activeNpcId"] == npc
        assert visitar(client, url).status_code == 409
        for texto in ["   ", "x" * 601]:
            assert enviar(client, url, texto).status_code == 422
        estado = client.post(url + "/visits/end").json()
        assert estado["remainingVisits"] == 2 - i
        assert estado["period"] == ["meio_dia", "tarde", "noite"][i]
        assert npc in estado["visitedNpcIds"]
        assert visitar(client, url, npc).status_code == 409
    assert estado["nightfall"] and not estado["availableNpcIds"]
    assert visitar(client, url).status_code == 409
    assert enviar(client, url).status_code == 422


def test_falha_e_efeitos_preservados(client):
    url = criar(client)
    visitar(client, url)
    with api.partida(url.split("/")[-1]) as sessao:
        def falhar(*args, **kwargs):
            estado = sessao.estado
            estado.comprar(NPCS["bruno"], "cerveja", 1)
            estado.missoes["M"] = {"npc": "bruno", "titulo": "Teste", "aceita": False}
            estado.aceitar(NPCS["bruno"], "M")
            yield trecho("parcial")
            raise RuntimeError("dado privado")

        sessao.agentes["bruno"].stream.side_effect = falhar
    r = enviar(client, url)
    assert [e["type"] for e in eventos(r)] == ["chunk", "error"]
    assert "dado privado" not in r.text
    estado = client.get(url).json()
    assert estado["inventory"] == {"cerveja": 1}
    assert estado["coins"] == 50 - NPCS["bruno"].loja["cerveja"]
    assert estado["trust"]["bruno"] == 2
    assert estado["quests"]["M"]["aceita"]


def test_bloqueio_durante_resposta(client):
    url = criar(client)
    visitar(client, url)
    inicio, continuar = Event(), Event()

    def aguardar(*args, **kwargs):
        yield trecho("1")
        inicio.set()
        assert continuar.wait(5)
        yield trecho("2")

    with api.partida(url.split("/")[-1]) as sessao:
        sessao.agentes["bruno"].stream.side_effect = aguardar
    with ThreadPoolExecutor() as executor:
        resposta = executor.submit(enviar, client, url)
        try:
            assert inicio.wait(5)
            assert enviar(client, url).status_code == 409
            assert client.post(url + "/visits/end").status_code == 409
            assert client.delete(url).status_code == 409
            assert visitar(client, criar(client)).status_code == 200
        finally:
            continuar.set()
        assert eventos(resposta.result())[-1]["type"] == "done"
    assert client.post(url + "/visits/end").status_code == 200


def test_falhas_do_provedor_nao_expoem_detalhes(client, monkeypatch):
    url = criar(client)
    visitar(client, url)
    with api.partida(url.split("/")[-1]) as sessao:
        sessao.analisar.invoke.side_effect = RuntimeError("dado privado")
    falha = enviar(client, url)
    assert falha.status_code == 503
    assert "dado privado" not in falha.text
    assert client.get(url).json()["activeNpcId"] == "bruno"

    monkeypatch.setattr(sessoes, "init_chat_model", Mock(side_effect=ValueError("dado privado")))
    falha = client.post("/api/games")
    assert falha.status_code == 503
    assert "dado privado" not in falha.text
