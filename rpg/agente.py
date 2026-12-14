"""Funcionalidades 3 (streaming) e 5 (memória)."""
from langchain.agents import create_agent
from langchain.agents.middleware import (ModelCallLimitMiddleware,
    SummarizationMiddleware, dynamic_prompt)
from .cadeias import montar_sistema
from .ferramentas import criar_ferramentas

def criar_npc(npc, estado, modelo, memoria):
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

def falar(agente, fala: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    entrada = {"messages": [{"role": "user", "content": fala}]}
    for pedaco, meta in agente.stream(entrada, config, stream_mode="messages"):
        # só o texto do NPC; ignora JSON de tools, da missão e do resumo
        if meta.get("langgraph_node") == "model" and pedaco.text:
            yield pedaco.text
