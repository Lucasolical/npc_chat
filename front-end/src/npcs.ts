import aldricNeutral from './assets/npcs/aldric.jpg'
import aldricAngry from './assets/npcs/aldric_anger.jpg'
import brunoNeutral from './assets/npcs/bruno.jpg'
import brunoAngry from './assets/npcs/bruno_anger.jpg'
import lanserNeutral from './assets/npcs/lanser.jpg'
import lanserAngry from './assets/npcs/lanser_anger.jpg'
import lyraNeutral from './assets/npcs/lyra.jpg'
import lyraAngry from './assets/npcs/lyra_anger.jpg'
import silasNeutral from './assets/npcs/silas.jpg'
import silasAngry from './assets/npcs/silas_anger.jpg'

export type Npc = {
  name: string
  role: string
  expressions: { neutral: string; angry: string }
}

export const npcs = {
  bruno: { name: 'Bruno', role: 'Estalajadeiro', expressions: { neutral: brunoNeutral, angry: brunoAngry } },
  silas: { name: 'Silas', role: 'Bardo', expressions: { neutral: silasNeutral, angry: silasAngry } },
  aldric: { name: 'Aldric', role: 'Guarda do portão', expressions: { neutral: aldricNeutral, angry: aldricAngry } },
  lyra: { name: 'Lyra', role: 'Mercadora', expressions: { neutral: lyraNeutral, angry: lyraAngry } },
  lanser: { name: 'Lanser', role: 'Mago', expressions: { neutral: lanserNeutral, angry: lanserAngry } },
} as const satisfies Record<string, Npc>

export type NpcId = keyof typeof npcs
