from dataclasses import dataclass, field

@dataclass(frozen=True)
class NPC:
    id: str
    nome: str
    papel: str
    personalidade: str
    objetivo: str
    gancho: str                                   # problema que origina a missão
    segredos: tuple[tuple[int, str], ...]         # (confiança mínima, segredo)
    loja: dict[str, int] = field(default_factory=dict)  # item -> preço
    apoio_batalha: str | None = None

NPCS = {n.id: n for n in (
    NPC("bruno", "Bruno", "estalajadeiro", "desconfiado, resmungão, frases curtas",
        "proteger a estalagem", "barris somem da adega à noite",
        ((1, "Viajantes viram fumaça nas Montanhas Cinzentas."),
         (3, "Bruno esconde no porão uma escama de dragão.")),
        {"cerveja": 3, "ensopado": 5, "quarto": 12},
        apoio_batalha="Escama de dragão"),
    NPC("lyra", "Lyra", "mercadora", "simpática, esperta, adora pechinchar",
        "lucrar sem perder clientes", "uma caravana sumiu na estrada norte",
        ((2, "A caravana levava ovos de origem desconhecida."),),
        {"pocao": 25, "corda": 8, "tocha": 2, "espada": 60},
        apoio_batalha="Poção de cura"),
    NPC("aldric", "Aldric", "guarda do portão", "formal, rígido, leal ao barão",
        "manter a ordem", "lobos rondam o moinho velho",
        ((2, "O barão paga tributo ao dragão em segredo."),),
        apoio_batalha="Ajuda dos guardas da vila"),
)}
