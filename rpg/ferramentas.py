"""Funcionalidade 4: tools ligadas ao estado e ao NPC atual (closure)."""
import json
from langchain_core.tools import tool
from .cadeias import cadeia_missao

def criar_ferramentas(npc, estado, modelo):
    @tool
    def verificar_moedas() -> int:
        """Informa quantas moedas o jogador tem."""
        return estado.moedas

    @tool
    def consultar_inventario() -> dict:
        """Lista os itens do jogador."""
        return estado.inventario

    @tool
    def consultar_loja() -> dict:
        """Lista os itens e preços que você vende."""
        return {item: estado.preco(npc, item) for item in npc.loja}

    @tool
    def comprar_itens(item: str, quantidade: int = 1) -> str:
        """Vende um item ao jogador, somente quando ele pedir para comprar."""
        return estado.comprar(npc, item, quantidade)

    @tool
    def propor_missao() -> str:
        """Gera ou recupera a sua missão, quando o jogador pedir trabalho."""
        atual = estado.missao_de(npc.id)
        if not atual:
            try:
                missao = cadeia_missao(modelo).invoke(
                    {"nome": npc.nome, "papel": npc.papel, "gancho": npc.gancho})
            except Exception:
                return "FALHA: não foi possível criar a missão agora."
            atual = (f"M-{npc.id}", {**missao.model_dump(), "npc": npc.id, "aceita": False})
            estado.missoes[atual[0]] = atual[1]
        return json.dumps({"id": atual[0], **atual[1]}, ensure_ascii=False)

    @tool
    def aceitar_missoes(missao_id: str) -> str:
        """Registra o aceite de uma missão já proposta, se o jogador aceitar."""
        return estado.aceitar(npc, missao_id)

    return [verificar_moedas, consultar_inventario, consultar_loja,
            comprar_itens, propor_missao, aceitar_missoes]
