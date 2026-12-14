from rpg.estado import Estado
from rpg.npcs import NPCS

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
