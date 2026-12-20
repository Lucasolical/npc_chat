from dataclasses import dataclass, field

@dataclass(frozen=True)
class NPC:
    id: str
    nome: str
    papel: str
    personalidade: str
    objetivo: str
    gancho: str                                   # problema que origina a missão
    loja: dict[str, int] = field(default_factory=dict)  # item -> preço

NPCS = {n.id: n for n in (
    NPC("bruno", "Bruno", "estalajadeiro", "desconfiado, resmungão, frases curtas",
        "proteger a estalagem", "barris somem da adega à noite",
        {"cerveja": 3, "ensopado": 5, "quarto": 12}),
    NPC("lyra", "Lyra", "mercadora", "simpática, esperta, adora pechinchar",
        "lucrar sem perder clientes", "uma caravana sumiu na estrada norte",
        {"pocao": 25, "corda": 8, "tocha": 2, "espada": 60}),
    NPC("aldric", "Aldric", "guarda do portão", "formal, rígido, leal ao barão",
        "manter a ordem", "lobos rondam o moinho velho"),
    NPC("tinyno", "tinyno", "bardo", "simpático, esperto, gosta de falar",
        "proteger seu violão", "criar uma musica sobre um dragão"),
    NPC("grimon", "grimon", "mago", "desconfiado, sábio, fala em enigmas",
        "eliminar o dragão", "vingar sua antiga vila"),
)}
