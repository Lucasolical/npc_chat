import type { NpcId } from '../npcs'

type Quest = {
  npc: NpcId
  titulo: string
  descricao: string
  recompensa: number
  aceita: boolean
}

export type Ending = {
  title: string
  victory: boolean
  description: string
  narrative: string | null
}

export type GameState = {
  ending: Ending | null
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
  trust: Record<NpcId, number>
  irritation: Record<NpcId, number>
  irritationLimit: number
}

export type Reaction = { type: 'reaction'; npcId: NpcId; irritationIncreased: boolean }

type StreamEvent =
  | Reaction
  | { type: 'chunk'; text: string }
  | { type: 'fallback'; text: string }
  | { type: 'done'; state: GameState }
  | { type: 'error'; message: string }

export class GameError extends Error {
  readonly status: number

  constructor(message: string, status = 0) {
    super(message)
    this.status = status
  }
}

async function request(path: string, method: string, body?: object, signal?: AbortSignal) {
  const response = await fetch('/api/games' + path, {
    method,
    signal,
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
export async function getGame(id: string, signal?: AbortSignal): Promise<GameState> {
  const response = await request('/' + id, 'GET', undefined, signal)
  return response.json()
}
export const startVisit = (id: string, npcId: NpcId) => state(`/${id}/visits`, 'POST', { npcId })
export const endVisit = (id: string) => state(`/${id}/visits/end`, 'POST')
export const deleteGame = (id: string) => request('/' + id, 'DELETE')

export async function sendMessage(
  id: string,
  text: string,
  onChunk: (text: string) => void,
  onReaction: (reaction: Reaction) => void,
) {
  const response = await request(`/${id}/messages`, 'POST', { text })
  return readStream(response, onChunk, onReaction)
}

export async function streamEnding(id: string, signal: AbortSignal, onChunk: (text: string) => void) {
  const response = await request(`/${id}/ending`, 'POST', undefined, signal)
  return readStream(response, onChunk)
}

async function readStream(
  response: Response,
  onChunk: (text: string) => void,
  onReaction?: (reaction: Reaction) => void,
) {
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
        // O evento done traz a narrativa definitiva, inclusive em caso de fallback.
        if (event.type === 'fallback') continue
        if (event.type === 'done') return event.state
        if (event.type === 'reaction') onReaction?.(event)
        if (event.type === 'chunk') onChunk(event.text)
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
}
