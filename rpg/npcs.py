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
    expulsao: str = "Não volte mais aqui, forasteiro!"

NPCS = {n.id: n for n in (
    NPC("bruno", "Bruno", "estalajadeiro", "desconfiado, resmungão, frases curtas",
        "proteger a estalagem", "Tem um bardo maluco na cidade",
        {"cerveja": 3, "ensopado": 5, "quarto": 12},
        expulsao="Já chega! Não volte mais aqui, forasteiro! Saia da minha estalagem."),
    NPC("lyra", "Lyra", "mercadora", "simpática, esperta, adora pechinchar",
        "lucrar sem perder clientes", "uma caravana sumiu na estrada norte",
        {"pocao": 25, "corda": 8, "tocha": 2, "espada": 30,},
        expulsao="Cansei da sua grosseria! Não volte mais à minha loja, forasteiro!"),
    NPC("aldric", "Aldric", "guarda do portão", "formal, rígido",
        "proteger a cidade", "o mago seria capaz de derrotar o dragão se tivesse ajuda",
        {"espada velha": 0},
        expulsao="Ultrapassou todos os limites. Não volte mais aqui, forasteiro, ou irá para a cela!"),
    NPC("silas", "Silas", "bardo", "simpático, esperto, gosta de falar",
        "proteger seu violão", "criar uma musica sobre um dragão derrotado pelo poder musical",
        {"flauta antiga": 20},
        expulsao="Chega de insultos! Não quero mais conversa com você, vá embora!"),
    NPC("lanser", "Lanser", "mago", "desconfiado, sábio, fala em enigmas",
        "eliminar o dragão", "vingar sua antiga vila com a magia que estudou só pra isso",
        {"pedra brilhante": 8},
        expulsao="Sua insolência esgotou minha paciência. Não volte mais aqui, forasteiro!"),
)}
