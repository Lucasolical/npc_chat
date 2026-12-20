from rpg import decisao
from rpg.conversas import RegistroConversa
from rpg.decisao import ResultadoBatalha
from rpg.estado import Estado


class ChainFake:
    def __init__(self, resultado):
        self.resultado = resultado
        self.entrada = None

    def invoke(self, entrada):
        self.entrada = entrada
        return self.resultado


def test_avaliar_batalha_considera_apenas_apoios_conquistados(monkeypatch):
    estado = Estado()
    estado.registrar_conversa(
        RegistroConversa("manha", "bruno", True, "Escama de dragão")
    )
    estado.registrar_conversa(
        RegistroConversa("meio_dia", "lyra", False, None)
    )
    chain = ChainFake(ResultadoBatalha(resultado="sucesso"))
    monkeypatch.setattr(decisao, "cadeia_decidir_batalha", lambda modelo: chain)

    resultado = decisao.avaliar_resultado_batalha(modelo=None, estado=estado)

    assert resultado.resultado == "sucesso"
    assert chain.entrada == {"ajudas": "- Escama de dragão"}
