import { useRef } from 'react'
import type { Game } from '../../hooks/useGame'
import type { GameState } from '../../services/gameApi'
import { npcs, type NpcId } from '../../npcs'
import './GameStatus.css'

const periods = { manha: 'Manhã', meio_dia: 'Meio-dia', tarde: 'Tarde', noite: 'Noite' }

type GameStatusProps = {
  state: GameState
  game: Game
  onBack: () => void
}

export default function GameStatus({ state, game, onBack }: GameStatusProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const items = Object.entries(state.inventory)
  const quests = Object.entries(state.quests)

  const trust = Object.entries(state.trust)
    .map(([id, value]) => `${npcs[id as NpcId].name}: ${value}`)
    .join(' · ')

  return (
    <div className="game-status">
      <button type="button" onClick={() => dialog.current?.showModal()} disabled={game.busy || game.needsSync}>
        Estado da partida
      </button>
      {game.error && (
        <div className="game-error" role="alert">
          {game.error}
          {game.needsSync && !game.expired && (
            <button onClick={game.refresh} disabled={game.busy}>Sincronizar</button>
          )}
          {game.expired && <button onClick={onBack}>Voltar ao menu</button>}
          {!game.needsSync && <button onClick={game.dismissError}>Fechar aviso</button>}
        </div>
      )}
      <dialog className="game-dialog" ref={dialog} aria-labelledby="status-title">
        <h2 id="status-title">Estado da partida</h2>
        <p>{periods[state.period]} · {state.time}</p>
        <p>Visitas restantes: {state.remainingVisits} · Moedas: {state.coins}</p>
        <p>Inventário: {items.map(([item, amount]) => `${amount} × ${item}`).join(', ') || 'vazio'}</p>
        <h3>Missões</h3>
        {!quests.length && <p>Nenhuma missão.</p>}
        {quests.map(([id, quest]) => (
          <p key={id}>
            <strong>{quest.titulo}</strong> · {npcs[quest.npc].name} · {quest.aceita ? 'Aceita' : 'Oferecida'}
            <br />{quest.descricao} · {quest.recompensa} moedas
          </p>
        ))}
        {trust && <><h3>Confiança</h3><p>{trust}</p></>}
        <form method="dialog"><button>Fechar</button></form>
      </dialog>
    </div>
  )
}
