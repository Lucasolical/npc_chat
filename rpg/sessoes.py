"""Uma partida em memória por jogador, com acesso exclusivo por operação."""
import os
from dataclasses import dataclass, field
from threading import Lock
from time import monotonic
from uuid import uuid4

from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver

from .agente import criar_npc
from .cadeias import cadeia_analise
from .estado import Estado
from .npcs import NPCS


@dataclass
class Sessao:
    estado: Estado
    agentes: dict
    analisar: object
    modelo: object
    desfecho: dict[str, str | bool] | None = None
    narrativa: str | None = None
    id: str = field(default_factory=lambda: uuid4().hex)
    ultimo_uso: float = field(default_factory=monotonic)
    ocupada: bool = False


def nova_sessao() -> Sessao:
    modelo = init_chat_model(os.environ["MODELO"], temperature=0.3)
    estado, memoria = Estado(), InMemorySaver()
    agentes = {i: criar_npc(n, estado, modelo, memoria) for i, n in NPCS.items()}
    return Sessao(estado, agentes, cadeia_analise(modelo), modelo)


class Sessoes:
    def __init__(self):
        self._ativas: dict[str, Sessao] = {}
        self._trava = Lock()

    def _expirar(self):
        limite = monotonic() - 3600
        for chave, sessao in list(self._ativas.items()):
            if not sessao.ocupada and sessao.ultimo_uso < limite:
                del self._ativas[chave]

    def criar(self) -> Sessao:
        sessao = nova_sessao()
        with self._trava:
            self._expirar()
            self._ativas[sessao.id] = sessao
        return sessao

    def reservar(self, chave: str) -> Sessao:
        # A trava do registro nunca fica retida durante uma chamada ao modelo.
        with self._trava:
            self._expirar()
            sessao = self._ativas[chave]
            if sessao.ocupada:
                raise BlockingIOError
            sessao.ocupada = True
            return sessao

    def liberar(self, sessao: Sessao):
        with self._trava:
            sessao.ultimo_uso = monotonic()
            sessao.ocupada = False

    def excluir(self, sessao: Sessao):
        with self._trava:
            del self._ativas[sessao.id]
