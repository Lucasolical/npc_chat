import { useLayoutEffect, useRef, useState } from 'react'
import type { Npc } from '../../npcs'
import type { Turn } from './Encounter'
import './EncounterScene.css'

type EncounterSceneProps = {
  npc: Npc
  place: string
  titleId: string
  turns: Turn[]
  sending: boolean
  angry: boolean
}

export default function EncounterScene({ npc, place, titleId, turns, sending, angry }: EncounterSceneProps) {
  const [angryReady, setAngryReady] = useState(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const history = useRef<HTMLDialogElement>(null)

  useLayoutEffect(() => {
    heading.current?.focus()
  }, [])

  return (
    <>
      <div className="scene-art" aria-hidden="true">
        <img src={npc.expressions.neutral} alt="" />
        <img
          className="scene-anger"
          data-active={angry && angryReady}
          src={npc.expressions.angry}
          onLoad={() => setAngryReady(true)}
          alt=""
        />
      </div>
      <p className="scene-place" id="encounter-place">{place}</p>
      <div className="scene-speaker">
        <h1 id={titleId} ref={heading} tabIndex={-1} aria-describedby="encounter-place">
          {npc.name}
        </h1>
        {turns.length > 0 && (
          <button type="button" aria-haspopup="dialog" onClick={() => history.current?.showModal()}>
            Histórico
          </button>
        )}
      </div>
      <dialog className="game-dialog scene-history" ref={history} aria-labelledby="history-title">
        <h2 id="history-title">Histórico</h2>
        <div tabIndex={0} role="region" aria-label="Conversa completa">
          {turns.map((turn, index) => (
            <div key={index}>
              <p><strong>Você</strong> {turn.text}</p>
              <p><strong>{npc.name}</strong> {turn.reply}</p>
              {turn.failed && <small>Resposta não concluída.</small>}
              {!turn.failed && !turn.reply && (
                <small>{sending && index === turns.length - 1 ? 'Aguardando resposta…' : 'Sem resposta.'}</small>
              )}
            </div>
          ))}
        </div>
        <form method="dialog">
          <button autoFocus>Fechar</button>
        </form>
      </dialog>
    </>
  )
}
