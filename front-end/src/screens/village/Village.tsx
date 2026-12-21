import { useLayoutEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent } from 'react'
import type { GameState } from '../../services/gameApi'
import Ember from '../../components/ember/Ember'
import { locations, type LocationId, type VillageLocation } from './locations'
import './Village.css'

type VillageProps = {
  state: GameState
  image: string
  previousImage: string | null
  blocked: boolean
  onSelect: (location: VillageLocation) => void
}

function Village({ state, image, previousImage, blocked, onSelect }: VillageProps) {
  const village = useRef<HTMLElement>(null)
  const [active, setActive] = useState<LocationId | null>(null)
  const [backdrop, setBackdrop] = useState(previousImage !== image ? previousImage : null)
  const [loaded, setLoaded] = useState(false)
  const remaining = state.remainingVisits
  const visitLabel = remaining === 1 ? 'Visita restante' : 'Visitas restantes'

  useLayoutEffect(() => {
    village.current?.focus()
  }, [])

  function handleKeyDown(event: KeyboardEvent<SVGPathElement>, location: VillageLocation) {
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    if (!blocked && !event.repeat) onSelect(location)
  }

  return (
    <section
      className="village"
      ref={village}
      tabIndex={-1}
      aria-label="Grimália"
      aria-describedby="village-instructions"
    >
      <div className={previousImage ? 'village-map' : 'village-map village-entry'}>
        {backdrop && <img src={backdrop} alt="" draggable={false} />}
        <img
          src={image}
          alt=""
          draggable={false}
          decoding="sync"
          className={backdrop ? (loaded ? 'village-crossfade' : 'village-pending') : undefined}
          onLoad={() => setLoaded(true)}
          onAnimationEnd={() => setBackdrop(null)}
        />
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
          {locations.map(location => {
            const { id, name, path } = location
            if (!state.availableNpcIds.includes(location.npcId)) return null
            return (
              <g key={id} className={active === id ? 'location highlighted' : 'location'}>
                <rect
                  className="location-light"
                  width="100%"
                  height="100%"
                  mask={`url(#light-${id})`}
                />
                <path
                  aria-disabled={blocked}
                  d={path}
                  role="button"
                  aria-label={name}
                  tabIndex={0}
                  onPointerMove={event => {
                    if (event.pointerType !== 'touch' && active !== id) setActive(id)
                  }}
                  onPointerLeave={event => {
                    if (event.pointerType !== 'touch' && active === id) setActive(null)
                  }}
                  onFocus={event => {
                    if (event.currentTarget.matches(':focus-visible')) setActive(id)
                  }}
                  onBlur={() => {
                    if (active === id) setActive(null)
                  }}
                  onKeyDown={event => handleKeyDown(event, location)}
                  onClick={() => !blocked && onSelect(location)}
                />
              </g>
            )
          })}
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
        <div className="village-visits" role="img" aria-label={`${remaining} ${visitLabel.toLowerCase()}`}>
          {visitLabel}
          <div className="visit-embers" aria-hidden="true">
            {Array.from({ length: remaining }, (_, visit) => (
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
