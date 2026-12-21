import { useRef, useState } from 'react'
import * as api from '../services/gameApi'
import type { GameState } from '../services/gameApi'
import type { NpcId } from '../npcs'

function describe(error: unknown) {
  return error instanceof api.GameError ? error.message : 'Falha de comunicação. Verifique o servidor.'
}

export function useGame() {
  const [state, setState] = useState<GameState | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [needsSync, setNeedsSync] = useState(false)
  const [expired, setExpired] = useState(false)
  const running = useRef(false)
  const generation = useRef(0)

  function leave() {
    generation.current++
    running.current = false
    if (state) void api.deleteGame(state.gameId).catch(() => {})
    setState(null)
    setBusy(false)
    setError('')
    setExpired(false)
    setNeedsSync(false)
  }

  async function run(operation: () => Promise<GameState>, syncing = false) {
    if (running.current) return false
    const current = generation.current
    running.current = true
    setBusy(true)
    setError('')
    try {
      const next = await operation()
      if (current !== generation.current) {
        void api.deleteGame(next.gameId).catch(() => {})
        return false
      }
      setState(next)
      setNeedsSync(false)
      return true
    } catch (error) {
      let failure = error
      if (current !== generation.current) return false
      setError(describe(failure))
      // Uma falha de rede pode ocorrer depois de a ação ter alterado a partida.
      // Consultar novamente é seguro. Reenviar uma compra não seria.
      if (state && !syncing) {
        try {
          const latest = await api.getGame(state.gameId)
          if (current === generation.current) setState(latest)
          return false
        } catch (syncError) {
          failure = syncError
        }
      }
      if (state && current === generation.current) {
        setError(describe(failure))
        setExpired(failure instanceof api.GameError && failure.status === 404)
        setNeedsSync(true)
      }
      return false
    } finally {
      if (current === generation.current) {
        running.current = false
        setBusy(false)
      }
    }
  }

  return {
    state, busy, error, needsSync, expired, leave,
    dismissError: () => setError(''),
    start: () => run(api.createGame),
    refresh: () => state && run(() => api.getGame(state.gameId), true),
    visit: (npcId: NpcId) => state && run(() => api.startVisit(state.gameId, npcId)),
    endVisit: () => state && run(() => api.endVisit(state.gameId)),
    send: (text: string, onChunk: (chunk: string) => void) =>
      state && run(() => api.sendMessage(state.gameId, text, onChunk)),
  }
}

export type Game = ReturnType<typeof useGame>
