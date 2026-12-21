import morning from '../../assets/village/village_morning.jpg'
import midday from '../../assets/village/village_midday.jpg'
import afternoon from '../../assets/village/village_afternoon.jpg'
import type { GameState } from '../../services/gameApi'

export const villageImages = {
  manha: morning,
  meio_dia: midday,
  tarde: afternoon,
} satisfies Record<Exclude<GameState['period'], 'noite'>, string>
