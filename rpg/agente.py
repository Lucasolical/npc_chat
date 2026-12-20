"""Funcionalidades 3 (streaming) e 5 (memória)."""
from langchain.agents import create_agent
from langchain.agents.middleware import (ModelCallLimitMiddleware,
    SummarizationMiddleware, dynamic_prompt)
from .cadeias import montar_sistema
from .ferramentas import criar_ferramentas

# Cria e configura o agente conversacional de um NPC com prompt dinâmico, ferramentas do jogo e memória de curto prazo.
def criar_npc(npc, estado, modelo, memoria):
    # Gera o prompt de sistema dinamicamente antes de cada chamada ao modelo para refletir o estado atual do jogo.
    @dynamic_prompt
    def prompt(request):  # recalculado a cada chamada: reflete compras do mesmo turno
        return montar_sistema(npc, estado)

    return create_agent(
        modelo, tools=criar_ferramentas(npc, estado, modelo), checkpointer=memoria,
        middleware=[
            prompt,
            SummarizationMiddleware(model=modelo, trigger=("messages", 30), keep=("messages", 12)),
            ModelCallLimitMiddleware(run_limit=6, exit_behavior="end"),
        ])

# Envia a fala do jogador ao agente em modo streaming e retorna apenas os trechos de texto gerados pelo NPC.
def falar(agente, fala: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    entrada = {"messages": [{"role": "user", "content": fala}]}
    for pedaco, meta in agente.stream(entrada, config, stream_mode="messages"):
        # só o texto do NPC; ignora JSON de tools, da missão e do resumo
        if meta.get("langgraph_node") == "model" and pedaco.text:
            yield pedaco.text
