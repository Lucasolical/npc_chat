from unittest.mock import Mock

import pytest
from langchain_core.messages import AIMessageChunk

import main
from rpg.cadeias import Analise
from rpg.conversas import RegistroConversa
from rpg.estado import Estado
from rpg.npcs import NPCS


def test_confirmacao_encerra_visita(monkeypatch):
    e = Estado()
    e.iniciar_visita("bruno")
    monkeypatch.setattr("builtins.input", lambda _: "sim")

    main.deixar(e)

    assert e.local_atual is None
    assert e.locais_visitados == ["bruno"]
    assert e.horario_atual() == "12:00"


@pytest.mark.parametrize("resposta", ["não", "", "talvez", KeyboardInterrupt(), EOFError()])
def test_cancelamento_preserva_visita(monkeypatch, resposta):
    e = Estado()
    e.iniciar_visita("bruno")
    antes = e.status_visitas()
    monkeypatch.setattr("builtins.input", Mock(side_effect=[resposta]))

    main.deixar(e)

    assert e.status_visitas() == antes


def test_deixar_sem_visita_nao_pede_confirmacao(monkeypatch):
    e = Estado()
    antes = e.status_visitas()
    entrada = Mock()
    monkeypatch.setattr("builtins.input", entrada)

    main.deixar(e)

    entrada.assert_not_called()
    assert e.status_visitas() == antes


def test_avancar_registra_conversa_e_fecha_visita(monkeypatch):
    estado = Estado()
    estado.iniciar_visita("bruno")
    transcript = ["Jogador: Ajude a vila.", "Bruno: Vou ajudar."]
    historicos = {"bruno": transcript.copy()}
    registro = RegistroConversa("manha", "bruno", True, "Escama de dragão")

    def registrar_conversa(_modelo, estado, *_):
        estado.registrar_conversa(registro)
        return registro

    avaliar = Mock(side_effect=registrar_conversa)
    modelo = Mock()
    monkeypatch.setattr(main, "avaliar_e_registrar_conversa", avaliar)

    main.deixar(
        estado, modelo=modelo, historicos=historicos,
        confirmar=False, exigir_conversa=True,
    )

    avaliar.assert_called_once_with(modelo, estado, "manha", "bruno", transcript)
    assert estado.conversas == {"manha": registro}
    assert estado.local_atual is None
    assert estado.locais_visitados == ["bruno"]
    assert historicos["bruno"] == []


def test_falha_ao_avaliar_preserva_visita_para_tentar_novamente(monkeypatch):
    estado = Estado()
    estado.iniciar_visita("bruno")
    historico = ["Jogador: Ajude a vila.", "Bruno: Vou ajudar."]
    historicos = {"bruno": historico.copy()}
    monkeypatch.setattr(
        main, "avaliar_e_registrar_conversa", Mock(side_effect=RuntimeError("indisponível"))
    )

    main.deixar(estado, modelo=Mock(), historicos=historicos, confirmar=False)

    assert estado.local_atual == "bruno"
    assert estado.locais_visitados == []
    assert historicos["bruno"] == historico


def test_partida_ate_anoitecer(monkeypatch, capsys):
    e = Estado()
    agentes = {npc_id: Mock() for npc_id in NPCS}
    agentes["bruno"].stream.return_value = [
        (AIMessageChunk(content="Bem-vindo"), {"langgraph_node": "model"}),
    ]
    analisar = Mock()
    analisar.invoke.return_value = Analise(categoria="jogo", atitude="neutra")
    monkeypatch.setenv("MODELO", "simulado")
    monkeypatch.setattr(main, "load_dotenv", Mock())
    monkeypatch.setattr(main, "init_chat_model", Mock())
    monkeypatch.setattr(main, "Estado", lambda: e)
    monkeypatch.setattr(main, "criar_npc", lambda npc, *_: agentes[npc.id])
    monkeypatch.setattr(main, "cadeia_analise", lambda _: analisar)

    def comandos():
        assert e.local_atual is None
        yield "/status"
        assert "Sem visita ativa" in capsys.readouterr().out
        yield "/locais"
        locais = capsys.readouterr().out
        assert all(npc_id in locais for npc_id in NPCS)
        yield "/npc bruno"
        assert e.local_atual == "bruno"
        yield "/npc lyra"
        assert e.local_atual == "bruno"
        yield "Olá"
        assert "Bem-vindo" in capsys.readouterr().out
        assert e.horario_atual() == "08:00"
        yield "/deixar"
        yield "s"
        assert e.horario_atual() == "12:00"
        yield "/npc lyra"
        yield "/deixar"
        yield "s"
        assert e.horario_atual() == "16:00"
        assert "dragão" not in capsys.readouterr().out.lower()
        yield "/npc aldric"
        yield "/deixar"
        yield "s"
        assert e.anoiteceu()
        assert capsys.readouterr().out.lower().count("dragão") == 1
        yield "Ainda está aí?"
        yield "/status"
        yield "/sair"

    entrada = Mock(side_effect=comandos())
    monkeypatch.setattr("builtins.input", entrada)
    main.main()

    assert next(entrada.side_effect, None) is None
    saida = capsys.readouterr().out
    assert "RECUSADO" in saida
    assert "20:00" in saida
    assert "dragão" not in saida.lower()
    assert e.locais_visitados == ["bruno", "lyra", "aldric"]
    analisar.invoke.assert_called_once_with({"fala": "Olá"})
    agentes["bruno"].stream.assert_called_once()
    agentes["lyra"].stream.assert_not_called()
    agentes["aldric"].stream.assert_not_called()
