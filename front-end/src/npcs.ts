export const npcs = {
  bruno: { name: 'Bruno', role: 'Estalajadeiro' },
  silas: { name: 'Silas', role: 'Bardo' },
  aldric: { name: 'Aldric', role: 'Guarda do portão' },
  lyra: { name: 'Lyra', role: 'Mercadora' },
  lanser: { name: 'Lanser', role: 'Mago' },
} as const satisfies Record<string, { name: string; role: string }>

export type NpcId = keyof typeof npcs
