import { useEffect, useRef, useState } from 'react'
import * as api from '../services/gameApi'
import type { GameState } from '../services/gameApi'
import type { NpcId } from '../npcs'

function describe(error: unknown) {
  return error instanceof api.GameError ? error.message : 'Falha de comunicação. Verifique o servidor.'
}

export function useGame(onVisitExit: () => Promise<void>) {
  const [state, setState] = useState<GameState | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [needsSync, setNeedsSync] = useState(false)
  const [expired, setExpired] = useState(false)
  const running = useRef(false)
  const generation = useRef(0)

  const [partialNarrative, setPartialNarrative] = useState('')
  const gameId = state?.gameId
  const ending = state?.ending

  useEffect(() => {
    if (!gameId || !ending || ending.narrative) return
    const controller = new AbortController()
    const { signal } = controller
    const current = generation.current

    function finish(narrative: string) {
      if (current !== generation.current || signal.aborted) return
      setState(previous => previous?.ending
        ? { ...previous, ending: { ...previous.ending, narrative } }
        : previous)
    }

    // O servidor tem 30 s para narrar. Mesmo sem conexão já temos o motivo oficial.
    const timeout = window.setTimeout(() => {
      finish(ending.description)
      controller.abort()
    }, 35000)

    api.streamEnding(gameId, signal, chunk => {
      if (!signal.aborted) setPartialNarrative(text => text + chunk)
    })
      .catch(() => api.getGame(gameId, signal))
      .then(latest => finish(latest.ending?.narrative || ending.description))
      .catch(() => finish(ending.description))
      .finally(() => window.clearTimeout(timeout))

    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [gameId, ending])

  function leave() {
    generation.current++
    running.current = false
    if (state) void api.deleteGame(state.gameId).catch(() => {})
    setState(null)
    setPartialNarrative('')
    setBusy(false)
    setError('')
    setExpired(false)
    setNeedsSync(false)
  }

  async function applyState(next: GameState, current: number) {
    if (state?.activeNpcId && !next.activeNpcId) await onVisitExit()
    if (current === generation.current) setState(next)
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
      await applyState(next, current)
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
          if (current === generation.current) await applyState(latest, current)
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
    state, busy, error, needsSync, expired, leave, partialNarrative,
    dismissError: () => setError(''),
    start: () => run(api.createGame),
    refresh: () => state && run(() => api.getGame(state.gameId), true),
    visit: (npcId: NpcId) => state && run(() => api.startVisit(state.gameId, npcId)),
    endVisit: () => state && run(() => api.endVisit(state.gameId)),
    send: (text: string, onChunk: (chunk: string) => void, onReaction: (reaction: api.Reaction) => void) =>
      state && run(() => api.sendMessage(state.gameId, text, onChunk, onReaction)),
  }
}

export type Game = ReturnType<typeof useGame>
