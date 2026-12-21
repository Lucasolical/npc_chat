import { useLayoutEffect, useRef, type MouseEventHandler } from 'react'
import { npcs } from '../../npcs'
import type { VillageLocation } from '../village/locations'
import './Encounter.css'

type EncounterProps = {
  location: VillageLocation
  onClickCapture: MouseEventHandler<HTMLDivElement>
  onBack: () => void
}

function Encounter({ location, onClickCapture, onBack }: EncounterProps) {
  const heading = useRef<HTMLHeadingElement>(null)
  const npc = npcs[location.npcId]
  const titleId = `encounter-${location.npcId}`

  useLayoutEffect(() => {
    heading.current?.focus()
  }, [])

  return (
    <div className="encounter" onClickCapture={onClickCapture}>
      <section className="encounter-content" aria-labelledby={titleId}>
        <header>
          <p id="encounter-place">{location.name}</p>
          <h1 id={titleId} ref={heading} tabIndex={-1} aria-describedby="encounter-place">
            {npc.name} <span>{npc.role}</span>
          </h1>
        </header>

        <div className="encounter-dialogue" role="log" aria-label="Diálogo" />

        <div className="encounter-reply">
          <input type="text" aria-label="Sua resposta" placeholder="Escreva sua resposta…" disabled />
          <button type="button" disabled>Enviar</button>
        </div>
      </section>

      <button type="button" className="encounter-back" onClick={onBack} aria-keyshortcuts="Escape">
        Voltar à vila
      </button>
    </div>
  )
}

export default Encounter
