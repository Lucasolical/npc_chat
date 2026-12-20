from collections.abc import Sequence
from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from .conversas import (
    Horario,
    RegistroConversa,
    cadeia_avaliar_conversa,
)
from .estado import Estado
from .npcs import NPCS


class ResultadoBatalha(BaseModel):
    resultado: Literal["sucesso", "fracasso"]


def cadeia_decidir_batalha(modelo):
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Avalie se o conjunto de ajudas obtidas permite derrotar o dragão. "
            "Use somente as ajudas listadas; não invente recursos. "
            "Responda sucesso apenas se elas forem suficientes; caso contrário, fracasso."
        ),
        ("human", "Ajudas obtidas:\n{ajudas}"),
    ])
    return prompt | modelo.with_structured_output(ResultadoBatalha)


def avaliar_e_registrar_conversa(
    modelo,
    estado: Estado,
    horario: Horario,
    npc_id: str,
    historico: Sequence[str],
) -> RegistroConversa:
    npc = NPCS[npc_id]
    if npc.apoio_batalha is None:
        raise ValueError(f"{npc.nome} não tem uma ajuda de batalha configurada.")

    avaliacao = cadeia_avaliar_conversa(modelo).invoke({
        "nome": npc.nome,
        "apoio": npc.apoio_batalha,
        "historico": "\n".join(historico),
    })
    registro = RegistroConversa(
        horario=horario,
        npc_id=npc_id,
        convencido=avaliacao.convencido,
        apoio=npc.apoio_batalha if avaliacao.convencido else None,
    )
    estado.registrar_conversa(registro)
    return registro


def avaliar_resultado_batalha(modelo, estado: Estado) -> ResultadoBatalha:
    ajudas = [
        conversa.apoio
        for conversa in estado.conversas.values()
        if conversa.convencido and conversa.apoio is not None
    ]
    return cadeia_decidir_batalha(modelo).invoke({
        "ajudas": "\n".join(f"- {ajuda}" for ajuda in ajudas) or "- Nenhuma"
    })
