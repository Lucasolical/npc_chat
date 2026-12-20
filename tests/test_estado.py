import pytest

from rpg.estado import Estado
from rpg.npcs import NPCS
from rpg.conversas import RegistroConversa

def test_sem_saldo_nao_altera_estado():
    e = Estado(moedas=10)
    assert e.comprar(NPCS["lyra"], "espada", 1).startswith("RECUSADO")
    assert e.moedas == 10 and not e.inventario

def test_quantidade_negativa():
    assert Estado().comprar(NPCS["lyra"], "tocha", -5).startswith("RECUSADO")

def test_compras_repetidas_nao_acumulam_confianca():
    e = Estado()
    for _ in range(3):
        e.comprar(NPCS["bruno"], "cerveja", 1)
    assert e.confianca("bruno") == 1

def test_missao_inexistente():
    assert Estado().aceitar(NPCS["aldric"], "M-999").startswith("RECUSADO")

def test_registrar_conversa():
    estado = Estado()
    registro = RegistroConversa("manha", "bruno", True, "Escama de dragão")

    estado.registrar_conversa(registro)

    assert estado.conversas["manha"] == registro

def test_nao_permite_repetir_npc_em_outro_horario():
    estado = Estado()
    estado.registrar_conversa(RegistroConversa("manha", "bruno", False, None))

    with pytest.raises(ValueError, match="já participou"):
        estado.registrar_conversa(RegistroConversa("meio_dia", "bruno", True, "Escama"))

def test_nao_sobrescreve_conversa_do_mesmo_horario():
    estado = Estado()
    estado.registrar_conversa(RegistroConversa("manha", "bruno", False, None))

    with pytest.raises(ValueError, match="Já existe uma conversa"):
        estado.registrar_conversa(RegistroConversa("manha", "lyra", True, "Poção"))
