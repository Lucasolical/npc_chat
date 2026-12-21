import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, PointerEvent } from 'react'
import Ember from '../../components/ember/Ember'
import villageMorning from '../../assets/village/village_morning.jpg'
import { locations, type LocationId } from './locations'
import './Village.css'

type VillageProps = {
  onSelect: (id: LocationId) => void
}

function Village({ onSelect }: VillageProps) {
  const village = useRef<HTMLElement>(null)
  const [active, setActive] = useState<LocationId | null>(null)
  const touchInput = useRef(false)
  const touchTimer = useRef<number | undefined>(undefined)

  useLayoutEffect(() => {
    village.current?.focus()
  }, [])

  useEffect(() => () => window.clearTimeout(touchTimer.current), [])

  function highlight(id: LocationId | null) {
    window.clearTimeout(touchTimer.current)
    setActive(id)
  }

  function handlePointerDown(event: PointerEvent<HTMLElement>) {
    touchInput.current = event.pointerType === 'touch'
    if (!(event.target instanceof SVGPathElement)) highlight(null)
  }

  function select(id: LocationId, temporary = false) {
    highlight(id)
    onSelect(id)
    if (temporary) touchTimer.current = window.setTimeout(() => setActive(null), 1500)
  }

  function handleKeyDown(event: KeyboardEvent<SVGPathElement>, id: LocationId) {
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    if (!event.repeat) select(id)
  }

  return (
    <section
      className="village"
      ref={village}
      tabIndex={-1}
      aria-label="Grimália"
      aria-describedby="village-instructions"
      onPointerDown={handlePointerDown}
    >
      <div className="village-map">
        <img src={villageMorning} alt="" draggable={false} />
        <span id="village-instructions" hidden>
          Use Tab para explorar os locais, Enter ou Espaço para selecionar e Esc para voltar ao menu.
        </span>
        <svg className="village-locations" viewBox="0 0 1344 756" role="group" aria-label="Locais de Grimália">
          <defs>
            <filter id="soft-light" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="10" />
            </filter>
            {locations.map(({ id, path }) => (
              <mask key={id} id={`light-${id}`}>
                <path d={path} fill="white" filter="url(#soft-light)" />
              </mask>
            ))}
          </defs>
          {locations.map(({ id, name, path }) => (
            <g key={id} className={active === id ? 'location highlighted' : 'location'}>
              <rect
                className="location-light"
                width="100%"
                height="100%"
                mask={`url(#light-${id})`}
              />
              <path
                d={path}
                role="button"
                aria-label={name}
                tabIndex={0}
                onPointerMove={event => {
                  if (event.pointerType !== 'touch' && active !== id) highlight(id)
                }}
                onPointerLeave={event => {
                  if (event.pointerType !== 'touch' && active === id) highlight(null)
                }}
                onFocus={() => highlight(id)}
                onBlur={() => {
                  if (active === id) highlight(null)
                }}
                onKeyDown={event => handleKeyDown(event, id)}
                onClick={() => select(id, touchInput.current)}
              />
            </g>
          ))}
        </svg>
        {locations.map(({ id, markerX, markerY }) => (
          <svg
            key={id}
            aria-hidden="true"
            className={active === id ? 'location-star highlighted' : 'location-star'}
            viewBox="0 0 24 28"
            style={{
              left: `${markerX / 1344 * 100}%`,
              top: `${markerY / 756 * 100}%`,
            }}
          >
            <path d="M12 1Q14 12 23 14Q14 16 12 27Q10 16 1 14Q10 12 12 1Z" />
            <path d="M12 7L14 14 12 21 10 14Z" fill="var(--color-ivory)" />
          </svg>
        ))}
        {locations.map(({ id, name, labelX, labelY }) => (
          <span
            key={id}
            aria-hidden="true"
            className={active === id ? 'location-name highlighted' : 'location-name'}
            style={{ '--label-x': `${labelX / 1344 * 100}%`, top: `${labelY / 756 * 100}%` } as CSSProperties}
          >
            {name}
          </span>
        ))}
        <div className="village-visits" role="img" aria-label="3 visitas restantes">
          Visitas restantes
          <div className="visit-embers" aria-hidden="true">
            {[1, 2, 3].map(visit => (
              <svg key={visit} viewBox="139 0 22 36" fill="currentColor">
                <Ember />
              </svg>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

export default Village
