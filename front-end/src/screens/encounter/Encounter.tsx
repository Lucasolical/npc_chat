import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { flushSync } from 'react-dom'
import type { Game } from '../../hooks/useGame'
import { npcs } from '../../npcs'
import type { VillageLocation } from '../village/locations'
import './Encounter.css'
import EncounterScene from './EncounterScene'

type EncounterProps = {
  location: VillageLocation
  game: Game
}

export type Turn = { text: string; reply: string; failed: boolean }

function Encounter({ location, game }: EncounterProps) {
  const confirmation = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const follow = useRef(true)
  const [draft, setDraft] = useState('')
  const [turns, setTurns] = useState<Turn[]>([])
  const [sending, setSending] = useState(false)
  const [angry, setAngry] = useState(false)
  const blocked = game.busy || game.needsSync
  const npc = npcs[location.npcId]
  const titleId = `encounter-${location.npcId}`
  const text = draft.trim()
  const tooLong = Array.from(text).length > 600

  useEffect(() => {
    if (!angry || sending) return
    const timer = window.setTimeout(() => setAngry(false), 1000)
    return () => window.clearTimeout(timer)
  }, [angry, sending])

  useLayoutEffect(() => {
    if (log.current && follow.current) log.current.scrollTop = log.current.scrollHeight
  }, [turns, sending])

  useEffect(() => {
    function handleEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape' || event.repeat || event.defaultPrevented || blocked) return
      if (document.fullscreenElement || document.querySelector('dialog[open]')) return
      event.preventDefault()
      confirmation.current?.showModal()
    }
    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [blocked])

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!text || tooLong || blocked || sending) return

    follow.current = true
    setAngry(false)
    setSending(true)
    setDraft('')
    setTurns(previous => [...previous, { text, reply: '', failed: false }])
    const index = turns.length
    const ok = await game.send(text, chunk => {
      setTurns(previous => previous.map((turn, i) =>
        i === index ? { ...turn, reply: turn.reply + chunk } : turn))
    }, reaction => {
      if (reaction.npcId !== location.npcId) return
      // A reação e o primeiro trecho podem chegar no mesmo pacote HTTP.
      flushSync(() => setAngry(reaction.irritationIncreased))
    })
    if (!ok) {
      setAngry(false)
      setTurns(previous => previous.map((turn, i) => i === index ? { ...turn, failed: true } : turn))
    }
    setSending(false)
    input.current?.focus()
  }

  const turn = turns.at(-1)

  return (
    <div className="encounter" data-npc={location.npcId}>
      <section className="encounter-content" aria-labelledby={titleId}>
        <EncounterScene
          npc={npc}
          place={location.name}
          titleId={titleId}
          turns={turns}
          sending={sending}
          angry={angry}
        />

        <div
          className="encounter-dialogue"
          ref={log}
          role="log"
          aria-label="Diálogo"
          aria-busy={sending}
          tabIndex={turn ? 0 : -1}
          onScroll={event => {
            const { scrollHeight, scrollTop, clientHeight } = event.currentTarget
            follow.current = scrollHeight - scrollTop - clientHeight < 40
          }}
        >
          {turn && (
            <div className="encounter-turn">
              {turn.reply && <blockquote><span className="speaker">{npc.name}: </span>{turn.reply}</blockquote>}
              {turn.failed && <small>Resposta não concluída.</small>}
              {!turn.failed && !turn.reply && !sending && <small>Sem resposta.</small>}
            </div>
          )}
          {sending && !turn?.reply && <small role="status">Aguardando resposta…</small>}
        </div>

        <form className="encounter-reply" onSubmit={submit}>
          <input
            ref={input}
            type="text"
            aria-label="Sua resposta"
            aria-invalid={tooLong}
            placeholder="O que você diz?"
            value={draft}
            onChange={event => setDraft(event.target.value)}
            readOnly={blocked}
            autoComplete="off"
          />
          <button type="submit" disabled={blocked || !text || tooLong}>Enviar</button>
          {tooLong && <small role="alert">Use até 600 caracteres.</small>}
        </form>
      </section>

      <button
        type="button"
        className="encounter-back"
        disabled={blocked}
        onClick={() => confirmation.current?.showModal()}
        aria-keyshortcuts="Escape"
      >
        Voltar à vila
      </button>
      <dialog ref={confirmation} className="game-dialog" aria-labelledby="leave-title">
        <h2 id="leave-title">Encerrar visita?</h2>
        <p>Ao sair, você não poderá voltar a este estabelecimento.</p>
        <form method="dialog">
          <button>Permanecer</button>
          <button onClick={() => void game.endVisit()}>Encerrar visita</button>
        </form>
      </dialog>
    </div>
  )
}

export default Encounter
