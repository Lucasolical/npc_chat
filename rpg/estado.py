"""Regras do jogo em Python puro: o LLM narra, o código decide."""
from dataclasses import dataclass, field
from threading import Lock
from .npcs import NPC

#periodos do dia:
#nome, inicio, fim
PERIODOS = (
    ("manhã", 5 * 60, 9 * 60),
    ("meio_dia", 9 * 60, 13 * 60),
    ("tarde", 13 * 60, 17 * 60),
)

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

    #passagem do tempo:
    minuto_do_dia: int = 5 * 60
    minutos_por_interacao: int = 30 #8 interações, se fosse 20 mins seriam 12

    def exibe_tempo(self) -> str:
        horas, minutos = divmod(self.minuto_do_dia, 60)
        return f"{horas:02d}: {minutos:02d}"


    def periodo_atual(self):
        for nome, inicio, fim in PERIODOS:
            if inicio <= self.minuto_do_dia < fim:
                return nome
        return None

    def avancar_tempo(self):
        if self.periodo_atual() is None:
            return False
        
        self.minuto_do_dia = min(
            self.minuto_do_dia + self.minutos_por_interacao, 17*60,
        )
        return True


    # Calcula o nível de confiança atual do NPC contando quantas fontes distintas foram registradas.
    def confianca(self, npc_id: str) -> int:
        return len(self.fontes.get(npc_id, set()))

    # Registra uma nova fonte de confiança para o NPC, garantindo que cada origem conte apenas uma vez.
    def ganhar_confianca(self, npc_id: str, fonte: str):
        self.fontes.setdefault(npc_id, set()).add(fonte)  # cada fonte conta 1 vez

    # Calcula o preço de um item na loja do NPC, aplicando 10% de desconto quando a confiança é 2 ou maior.
    def preco(self, npc: NPC, item: str) -> int:
        cheio = npc.loja[item]
        return max(1, round(cheio * 0.9)) if self.confianca(npc.id) >= 2 else cheio

    # Valida e executa a compra de itens com o NPC, atualizando moedas, estoque, inventário, confiança e eventos.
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

    # Busca e retorna o par (id, dados) da missão associada ao NPC, ou None se ainda não houver.
    def missao_de(self, npc_id: str) -> tuple[str, dict] | None:
        return next(((i, m) for i, m in self.missoes.items() if m["npc"] == npc_id), None)

    # Marca uma missão oferecida pelo NPC como aceita, atualizando a confiança e o registro de eventos da vila.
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
