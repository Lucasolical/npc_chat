import type { NpcId } from '../npcs'

type Quest = {
  npc: NpcId
  titulo: string
  descricao: string
  recompensa: number
  aceita: boolean
}

export type GameState = {
  gameId: string
  period: 'manha' | 'meio_dia' | 'tarde' | 'noite'
  time: string
  activeNpcId: NpcId | null
  visitedNpcIds: NpcId[]
  availableNpcIds: NpcId[]
  remainingVisits: number
  nightfall: boolean
  coins: number
  inventory: Record<string, number>
  quests: Record<string, Quest>
  trust: Partial<Record<NpcId, number>>
}

type StreamEvent =
  | { type: 'chunk'; text: string }
  | { type: 'done'; state: GameState }
  | { type: 'error'; message: string }

export class GameError extends Error {
  readonly status: number

  constructor(message: string, status = 0) {
    super(message)
    this.status = status
  }
}

async function request(path: string, method: string, body?: object) {
  const response = await fetch('/api/games' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: JSON.stringify(body),
    cache: 'no-store',
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new GameError(typeof error?.detail === 'string' ? error.detail :
      'Não foi possível comunicar com o servidor.', response.status)
  }
  return response
}

async function state(path: string, method: string, body?: object): Promise<GameState> {
  const response = await request(path, method, body)
  return response.json()
}

export const createGame = () => state('', 'POST')
export const getGame = (id: string) => state('/' + id, 'GET')
export const startVisit = (id: string, npcId: NpcId) => state(`/${id}/visits`, 'POST', { npcId })
export const endVisit = (id: string) => state(`/${id}/visits/end`, 'POST')
export const deleteGame = (id: string) => request('/' + id, 'DELETE')

export async function sendMessage(id: string, text: string, onChunk: (text: string) => void) {
  const response = await request(`/${id}/messages`, 'POST', { text })
  const reader = response.body?.pipeThrough(new TextDecoderStream()).getReader()
  if (!reader) throw new GameError('Não foi possível abrir a resposta.')

  // Um pacote HTTP pode dividir uma linha ou trazer vários eventos NDJSON.
  let pending = ''
  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) throw new GameError('A conexão terminou antes do fim da resposta.')
      const lines = (pending + value).split('\n')
      pending = lines.pop() ?? ''
      for (const line of lines) {
        if (!line.trim()) continue
        const event: StreamEvent = JSON.parse(line)
        if (event.type === 'error') throw new GameError(event.message)
        if (event.type === 'done') return event.state
        if (event.type === 'chunk') onChunk(event.text)
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
}
