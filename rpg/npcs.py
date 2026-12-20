from dataclasses import dataclass, field

@dataclass(frozen=True)
class NPC:
    id: str
    nome: str
    papel: str
    personalidade: str
    objetivo: str
    gancho: str                                   # problema que origina a missão
    segredos: tuple[tuple[int, str], ...] = ()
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
        {"pocao": 25, "corda": 8, "tocha": 2, "espada": 60}),
    NPC("aldric", "Aldric", "guarda do portão", "formal, rígido, não conta nada a fosrasteiros que não confie",
        "proteger a cidade", "o mago seria capaz de derrotar o dragão se tivesse ajuda",
        {"espada velha": 0}),
    NPC("silas", "Silas", "bardo", "simpático, esperto, gosta de falar",
        "proteger seu violão", "criar uma musica sobre um dragão derrotado pelo poder musical",
        {"flauta antiga": 20}),
    NPC("lanser", "Lanser", "mago", "desconfiado, sábio, fala em enigmas",
        "eliminar o dragão", "vingar sua antiga vila com a magia que estudou só pra isso",
        {"pedra brilhante": 8}),
)}
