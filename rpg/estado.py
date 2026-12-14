"""Regras do jogo em Python puro: o LLM narra, o código decide."""
from dataclasses import dataclass, field
from threading import Lock
from .npcs import NPC

@dataclass
class Estado:
    moedas: int = 50
    inventario: dict[str, int] = field(default_factory=dict)
    estoque: dict[tuple[str, str], int] = field(default_factory=dict)
    fontes: dict[str, set[str]] = field(default_factory=dict)  # origem da confiança
    missoes: dict[str, dict] = field(default_factory=dict)
    eventos: list[str] = field(default_factory=list)           # conhecidos na vila
    aviso: str = ""
    trava: Lock = field(default_factory=Lock, repr=False)      # tools podem rodar em paralelo

    def confianca(self, npc_id: str) -> int:
        return len(self.fontes.get(npc_id, set()))

    def ganhar_confianca(self, npc_id: str, fonte: str):
        self.fontes.setdefault(npc_id, set()).add(fonte)  # cada fonte conta 1 vez

    def preco(self, npc: NPC, item: str) -> int:
        cheio = npc.loja[item]
        return max(1, round(cheio * 0.9)) if self.confianca(npc.id) >= 2 else cheio

    def comprar(self, npc: NPC, item: str, quantidade: int) -> str:
        with self.trava:
            item = item.strip().lower().replace("ç", "c").replace("ã", "a")
            if item not in npc.loja:
                return f"RECUSADO: {npc.nome} não vende '{item}'."
            if quantidade < 1:
                return "RECUSADO: quantidade deve ser positiva."
            disponivel = self.estoque.get((npc.id, item), 5)
            if quantidade > disponivel:
                return f"RECUSADO: só há {disponivel} unidade(s)."
            total = self.preco(npc, item) * quantidade
            if total > self.moedas:
                return f"RECUSADO: custa {total}, o jogador tem {self.moedas}."
            self.moedas -= total
            self.estoque[(npc.id, item)] = disponivel - quantidade
            self.inventario[item] = self.inventario.get(item, 0) + quantidade
            self.ganhar_confianca(npc.id, "compra")
            self.eventos.append(f"O jogador comprou {quantidade}x {item} de {npc.nome}.")
            return f"OK: compra feita por {total}. Restam {self.moedas} moedas."

    def missao_de(self, npc_id: str) -> tuple[str, dict] | None:
        return next(((i, m) for i, m in self.missoes.items() if m["npc"] == npc_id), None)

    def aceitar(self, npc: NPC, missao_id: str) -> str:
        with self.trava:
            m = self.missoes.get(missao_id.strip())
            if not m or m["npc"] != npc.id:
                return "RECUSADO: essa missão não foi oferecida por este NPC."
            if m["aceita"]:
                return "RECUSADO: missão já aceita."
            m["aceita"] = True
            self.ganhar_confianca(npc.id, "missao")
            self.eventos.append(f"O jogador aceitou '{m['titulo']}' de {npc.nome}.")
            return "OK: missão aceita."
