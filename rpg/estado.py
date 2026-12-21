"""Regras do jogo em Python puro: o LLM narra, o código decide."""
from dataclasses import dataclass, field
from threading import Lock
from .npcs import NPC, NPCS

LIMITE_VISITAS = 3
LIMITE_IRRITACAO = 3

PERIODOS = (
    ("manha", "08:00"),
    ("meio_dia", "12:00"),
    ("tarde", "16:00"),
    ("noite", "20:00"),
)


@dataclass
class Estado:
    moedas: int = 50
    inventario: dict[str, int] = field(default_factory=dict)
    estoque: dict[tuple[str, str], int] = field(default_factory=dict)
    fontes: dict[str, set[str]] = field(default_factory=dict)  # origem da confiança
    penalidades: dict[str, set[str]] = field(default_factory=dict)
    missoes: dict[str, dict] = field(default_factory=dict)
    eventos: list[str] = field(default_factory=list)           # conhecidos na vila
    aviso: str = ""
    trava: Lock = field(default_factory=Lock, repr=False)      # tools podem rodar em paralelo
    local_atual: str | None = None
    locais_visitados: list[str] = field(default_factory=list)
    historico: list[dict[str, str]] = field(default_factory=list)
    irritacao: dict[str, int] = field(default_factory=dict)

    def irritacao_de(self, npc_id: str) -> int:
        return self.irritacao.get(npc_id, 0)

    def npc_irritado(self, npc_id: str) -> bool:
        if  self.irritacao_de(npc_id) == LIMITE_IRRITACAO -1:
             self.encerrar_visita()
        return self.irritacao_de(npc_id) >= LIMITE_IRRITACAO

    def irritar(self, npc_id: str, pontos: int = 1) -> int:
        with self.trava:
            total = self.irritacao.get(npc_id, 0) + pontos
            self.irritacao[npc_id] = total
            return total
            

    def iniciar_visita(self, npc_id: str) -> str:
        with self.trava:
            if self.anoiteceu():
                return "RECUSADO: já anoiteceu."
            if self.local_atual is not None:
                return "RECUSADO: já existe uma visita ativa."
            if npc_id not in NPCS:
                return "RECUSADO: estabelecimento inexistente."
            if npc_id in self.locais_visitados:
                return "RECUSADO: estabelecimento já visitado."
            self.local_atual = npc_id
            return "OK: visita iniciada."

    def encerrar_visita(self) -> str:
        with self.trava:
            if self.local_atual is None:
                return "RECUSADO: não há visita ativa."
            self.locais_visitados.append(self.local_atual)
            self.local_atual = None
            return "OK: visita encerrada."

    def periodo_atual(self) -> str:
        return PERIODOS[len(self.locais_visitados)][0]

    def horario_atual(self) -> str:
        return PERIODOS[len(self.locais_visitados)][1]

    def visitas_restantes(self) -> int:
        return LIMITE_VISITAS - len(self.locais_visitados)

    def anoiteceu(self) -> bool:
        return len(self.locais_visitados) >= LIMITE_VISITAS

    def locais_disponiveis(self) -> list[str]:
        if self.local_atual is not None or self.anoiteceu():
            return []
        return [npc_id for npc_id in NPCS if npc_id not in self.locais_visitados]

    def pode_conversar(self, npc_id: str) -> bool:
        return (
            self.local_atual is not None
            and self.local_atual == npc_id
            and not self.anoiteceu()
        )

    def status_visitas(self) -> dict:
        with self.trava:
            return {
                "periodo": self.periodo_atual(),
                "horario": self.horario_atual(),
                "local_atual": self.local_atual,
                "locais_visitados": self.locais_visitados.copy(),
                "locais_disponiveis": self.locais_disponiveis(),
                "visitas_encerradas": len(self.locais_visitados),
                "visitas_restantes": self.visitas_restantes(),
                "noite": self.anoiteceu(),
            }

    # Calcula o nível de confiança atual do NPC contando quantas fontes distintas foram registradas.
    def confianca(self, npc_id: str) -> int:
        positivas = len(self.fontes.get(npc_id, set()))
        negativas = len(self.penalidades.get(npc_id, set()))
        return max(0, positivas - negativas)

    # Registra uma nova fonte de confiança para o NPC, garantindo que cada origem conte apenas uma vez.
    def ganhar_confianca(self, npc_id: str, fonte: str):
        self.fontes.setdefault(npc_id, set()).add(fonte)  # cada fonte conta 1 vez

    def perder_confianca(self, npc_id: str, fonte: str):
        self.penalidades.setdefault(npc_id, set()).add(fonte)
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

    def registrar_conversa(self, npc_id: str, fala: str, resposta: str)-> None:
        with self.trava:
            self.historico.append({
                "npc_id": npc_id,
                "npc_nome": NPCS[npc_id].nome,
                "fala": fala,
                "resposta": resposta,
            })

    def formatar_historico(self) -> str:
        if not self.historico:
            return "o jogador não conversou com ninguem antes do ataque."
        linhas = []
        for turno in self.historico:
            linhas.append(
                f"[{turno['npc_nome']}] jogador: {turno['fala']}\n"
                f"[{turno['npc_nome']}] {turno['npc_nome']}: {turno['resposta']}"
            )
        return "\n".join(linhas)

    def resolver_final(self) -> dict[str, str | bool]:
        inv = self.inventario
        tem_pedra = inv.get("pedra brilhante", 0) >=1

        if inv.get("espada velha", 0) >=1 and tem_pedra:
            return{
                "vitoria": True,
                "titulo": "A Espada Lendaria",
                "descricao": ("A pedra brilhante se funde à espada velha, revelando uma "
                "lâmina lendária há muito perdida. Você abate o dragão!"
                ),
            }
        elif inv.get("flauta antiga", 0) >= 1 and tem_pedra:
            return {
                "vitoria": True,
                "titulo": "O Exército de Sombras",
                "descricao": (
                    "A pedra brilhante desperta uma aura negra na flauta antiga. "
                    "Ao tocar, um exército de sombras surge e subjuga o dragão!"
                ),
            }
        elif inv.get("cerveja",0) >= 5:
            return{
                "vitoria": False,
                "titulo": "Ressaca Fatal",
                "descricao": (
                    "Você enfrenta o dragão completamente bêbado após 5 cervejas, "
                    "tropeça na própria capa e perde bizarramente. O dragão destrói tudo."
                ),
            }
        elif inv.get("espada", 0) >= 1:
            return {
                "vitoria": False,
                "titulo": "espada fragil",
                "descricao": (
                    "você enfrenta o dragão com muita raça e furia, "
                    "mas sua espada não resiste a carapaça dura do dragão e quebra"
                    "só sobra as mãos nuas contra um grande dragão e te leva a derrota"
                )
            }
        return {
            "vitoria": False,
            "titulo": "Sem Preparo",
            "descricao": (
                "Você chega à batalha final sem um artefato capaz de deter "
                "o dragão. A vila sucumbe às chamas."
            ),
        }
        
