import { useRef } from 'react'
import type { Game } from '../../hooks/useGame'
import type { GameState } from '../../services/gameApi'
import { npcs, type NpcId } from '../../npcs'
import Ember from '../ember/Ember'
import './GameStatus.css'

const periods = { manha: 'Manhã', meio_dia: 'Meio-dia', tarde: 'Tarde', noite: 'Noite' }

const npcIds = Object.keys(npcs) as NpcId[]

type GameStatusProps = {
  state: GameState
  game: Game
  onBack: () => void
}

export default function GameStatus({ state, game, onBack }: GameStatusProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const items = Object.entries(state.inventory)

  return (
    <div className="game-status">
      <button type="button" onClick={() => dialog.current?.showModal()} disabled={game.busy || game.needsSync}>
        Diário de viagem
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
      <dialog className="game-dialog journal" ref={dialog} aria-labelledby="status-title">
        <h2 id="status-title">Diário de viagem</h2>
        <div className="journal-body" tabIndex={0} role="region" aria-label="Dados da partida">
          <dl className="journal-summary">
            <div>
              <dt>Período</dt>
              <dd>{periods[state.period]} · {state.time}</dd>
            </div>
            <div>
              <dt>Visitas restantes</dt>
              <dd>
                {state.remainingVisits}
                {Array.from({ length: state.remainingVisits }, (_, index) => (
                  <svg key={index} viewBox="139 0 22 36" aria-hidden="true" fill="currentColor">
                    <Ember />
                  </svg>
                ))}
              </dd>
            </div>
            <div>
              <dt>Moedas</dt>
              <dd>{state.coins}</dd>
            </div>
          </dl>

          <section className="journal-inventory">
            <h3>Inventário</h3>
            {items.length ? (
              <ul>
                {items.map(([item, amount]) => (
                  <li key={item}><strong>{amount} ×</strong> {item}</li>
                ))}
              </ul>
            ) : <p className="journal-empty">Inventário vazio.</p>}
          </section>

          <h3 id="relations-title">Relações</h3>
          <table aria-labelledby="relations-title">
            <thead>
              <tr>
                <th scope="col">Personagem</th>
                <th scope="col">Confiança</th>
                <th scope="col">Irritação</th>
              </tr>
            </thead>
            <tbody>
              {npcIds.map(id => {
                const level = state.irritation[id]
                const limit = state.irritationLimit
                return (
                  <tr key={id} aria-current={state.activeNpcId === id ? 'true' : undefined}>
                    <th scope="row">{npcs[id].name}</th>
                    <td>{state.trust[id]}</td>
                    <td>
                      <span className="journal-irritation" role="img" aria-label={`${level} de ${limit}`}>
                        <span className="journal-diamonds" aria-hidden="true">
                          {Array.from({ length: limit }, (_, index) => (
                            <span key={index} className={index < level ? 'filled' : undefined} />
                          ))}
                        </span>
                        {level}/{limit}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <form method="dialog"><button autoFocus>Fechar</button></form>
      </dialog>
    </div>
  )
}
