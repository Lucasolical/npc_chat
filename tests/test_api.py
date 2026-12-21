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
from rpg.estado import LIMITE_IRRITACAO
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
        assert [e["type"] for e in dados] == ["reaction", "chunk", "chunk", "done"]
        assert dados[1]["text"] + dados[2]["text"] == "Ação\n2"
        assert dados[-1]["state"] == client.get(a).json()
    assert agente.stream.call_count == 2
    assert client.delete(a).status_code == 204
    assert client.get(a).status_code == 404
    with api.partida(b.split("/")[-1]) as segunda:
        assert segunda.estado.local_atual is None
    segunda.ultimo_uso -= 3601
    assert client.get(b).status_code == 404


@pytest.mark.parametrize("npc_id", NPCS)
@pytest.mark.parametrize("categoria, atitude, inicial, aumentou", [
    ("jogo", "gentil", 0, False),
    ("jogo", "neutra", 1, False),
    ("jogo", "hostil", 0, True),
    ("jogo", "hostil", 1, True),
    ("manipulacao", "neutra", 0, True),
])
def test_reacao_antes_da_resposta(client, npc_id, categoria, atitude, inicial, aumentou):
    url = criar(client)
    visitar(client, url, npc_id)
    with api.partida(url.split("/")[-1]) as sessao:
        sessao.estado.irritar(npc_id, inicial)
        sessao.analisar.invoke.return_value = Analise(categoria=categoria, atitude=atitude)

    dados = eventos(enviar(client, url))
    assert [e["type"] for e in dados] == ["reaction", "chunk", "chunk", "done"]
    assert dados[0] == {"type": "reaction", "npcId": npc_id, "irritationIncreased": aumentou}
    assert dados[-1]["state"]["irritation"][npc_id] == inicial + int(aumentou)
    sessao.analisar.invoke.assert_called_once()


def test_reacao_preserva_npc_quando_visita_termina(client):
    url = criar(client)
    visitar(client, url, "lyra")
    with api.partida(url.split("/")[-1]) as sessao:
        sessao.estado.irritar("lyra", LIMITE_IRRITACAO - 1)
        sessao.analisar.invoke.return_value = Analise(categoria="jogo", atitude="hostil")
    dados = eventos(enviar(client, url))
    assert dados[0] == {"type": "reaction", "npcId": "lyra", "irritationIncreased": True}
    assert dados[-1]["state"]["activeNpcId"] is None
    assert dados[-1]["state"]["irritation"]["lyra"] == LIMITE_IRRITACAO


def test_relacoes_atualizadas_apos_conversa(client):
    url = criar(client)
    inicial = visitar(client, url).json()
    assert inicial["irritationLimit"] == LIMITE_IRRITACAO
    assert inicial["irritation"] == inicial["trust"] == dict.fromkeys(NPCS, 0)

    with api.partida(inicial["gameId"]) as sessao:
        sessao.analisar.invoke.side_effect = [
            Analise(categoria="jogo", atitude="gentil"),
            Analise(categoria="jogo", atitude="hostil"),
        ]
    gentil = eventos(enviar(client, url))[-1]["state"]
    assert gentil["trust"]["bruno"] == 1
    assert gentil["irritation"]["bruno"] == 0
    hostil = eventos(enviar(client, url))[-1]["state"]
    assert hostil["trust"]["bruno"] == 0
    assert hostil["irritation"] == {**inicial["irritation"], "bruno": 1}
    assert hostil == client.get(url).json()
    assert client.get(criar(client)).json()["irritation"] == inicial["irritation"]


def test_consultar_diario_nao_encerra_visita(client):
    url = criar(client)
    inicial = visitar(client, url, "lyra").json()
    nivel = LIMITE_IRRITACAO - 1
    with api.partida(inicial["gameId"]) as sessao:
        sessao.estado.irritar("lyra", nivel)
    esperado = {**inicial, "irritation": {**inicial["irritation"], "lyra": nivel}}
    for _ in range(2):
        assert client.get(url).json() == esperado
    with api.partida(inicial["gameId"]) as sessao:
        assert sessao.estado.local_atual == "lyra"
        assert sessao.estado.locais_visitados == []
        assert sessao.estado.historico == []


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
    assert [e["type"] for e in eventos(r)] == ["reaction", "chunk", "error"]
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


@pytest.fixture
def narrador(monkeypatch):
    cadeia = Mock()
    cadeia.stream.return_value = [
        AIMessageChunk(content="Primeiro trecho."),
        AIMessageChunk(content="\n\nSegundo trecho."),
    ]
    monkeypatch.setattr(api, "cadeia_final", lambda _: cadeia)
    return cadeia


def anoitecer(client, url):
    for npc in ("bruno", "lyra", "aldric"):
        assert visitar(client, url, npc).status_code == 200
        if npc == "bruno":
            assert enviar(client, url, "Uma fala registrada.").status_code == 200
        assert client.post(url + "/ending").status_code == 409
        estado = client.post(url + "/visits/end").json()
        if npc != "aldric":
            assert estado["ending"] is None
    return estado


@pytest.mark.parametrize("itens,titulo,vitoria", [
    ({"espada velha": 1, "pedra brilhante": 1}, "A Espada Lendaria", True),
    ({"flauta antiga": 1, "pedra brilhante": 1}, "O Exército de Sombras", True),
    ({"cerveja": 5}, "Ressaca Fatal", False),
    ({"espada": 1}, "espada fragil", False),
    ({}, "Sem Preparo", False),
    ({"flauta antiga": 1, "pedra brilhante": 1, "espada velha": 1}, "A Espada Lendaria", True),
])
def test_final_oficial_e_historico(client, narrador, itens, titulo, vitoria):
    url = criar(client)
    with api.partida(url.split("/")[-1]) as sessao:
        estado = sessao.estado
        estado.inventario.update(itens)
        estado.missoes["M"] = {"npc": "bruno", "titulo": "Teste", "aceita": True}
        estado.resolver_final = Mock(wraps=estado.resolver_final)
    partida = anoitecer(client, url)
    narrador.stream.assert_not_called()
    final = partida["ending"]
    assert final["title"] == titulo
    assert final["victory"] is vitoria
    assert final["narrative"] is None

    dados = eventos(client.post(url + "/ending"))
    assert [e["type"] for e in dados] == ["chunk", "chunk", "done"]
    resultado = dados[-1]["state"]
    assert resultado["ending"] == {**final, "narrative": "Primeiro trecho.\n\nSegundo trecho."}
    assert "Uma fala registrada." in estado.formatar_historico()
    assert "Ação\n2" in estado.formatar_historico()
    narrador.stream.assert_called_once_with({
        "resultado_texto": "VITÓRIA" if vitoria else "DERROTA",
        "motivo": final["description"],
        "inventario": itens or "nenhum item",
        "visitados": "bruno, lyra, aldric",
        "missoes": estado.missoes,
        "historico": estado.formatar_historico(),
    })
    assert eventos(client.post(url + "/ending")) == [dados[-1]]
    assert visitar(client, url, "silas").status_code == 409
    assert enviar(client, url, "Comprar uma cerveja").status_code == 422
    assert client.post(url + "/visits/end").status_code == 409
    assert client.get(url).json() == resultado
    estado.resolver_final.assert_called_once()
    narrador.stream.assert_called_once()
    nova = client.get(criar(client)).json()
    assert nova["ending"] is None and not nova["visitedNpcIds"] and not nova["inventory"]


@pytest.mark.parametrize("modo", ["antes", "durante", "vazio", "timeout"])
def test_fallback_definitivo(client, narrador, monkeypatch, modo):
    url = criar(client)
    final = anoitecer(client, url)["ending"]
    liberar = Event()

    def falhar(dados):
        if modo == "durante":
            yield AIMessageChunk(content="incompleto")
        if modo == "timeout":
            liberar.wait(2)
            yield AIMessageChunk(content="tardio")
            return
        if modo == "vazio":
            yield AIMessageChunk(content="  ")
            return
        raise RuntimeError("informação interna")

    narrador.stream.side_effect = falhar
    if modo == "timeout":
        monkeypatch.setattr(api, "LIMITE_NARRACAO", 0.1)
    try:
        dados = eventos(client.post(url + "/ending"))
    finally:
        liberar.set()
    assert dados[-2] == {"type": "fallback", "text": final["description"]}
    assert dados[-1]["state"]["ending"] == {**final, "narrative": final["description"]}
    assert eventos(client.post(url + "/ending")) == [dados[-1]]
    narrador.stream.assert_called_once()


def test_final_concorrente_e_contraditorio(client, narrador):
    url = criar(client)
    anoitecer(client, url)
    inicio, liberar = Event(), Event()

    def gerar(dados):
        inicio.set()
        liberar.wait(5)
        yield AIMessageChunk(content="Vitória!")

    narrador.stream.side_effect = gerar
    with ThreadPoolExecutor() as executor:
        resposta = executor.submit(client.post, url + "/ending")
        try:
            assert inicio.wait(5)
            assert client.post(url + "/ending").status_code == 409
            assert enviar(client, url).status_code == 409
            assert visitar(client, url).status_code == 409
        finally:
            liberar.set()
        final = eventos(resposta.result())[-1]["state"]["ending"]
    assert final["title"] == "Sem Preparo" and not final["victory"]
    narrador.stream.assert_called_once()
