import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, MouseEventHandler } from 'react'
import type { TextSpeed } from '../../settings'
import './Prologue.css'

type Moment = {
  duration: number
  glow: number
  lines: { text: string, delay: number, emphasis?: boolean }[]
}

const moments: Moment[] = [
  {
    duration: 7000,
    glow: 0.05,
    lines: [
      { text: 'Nas últimas semanas, um dragão tem reduzido vilas inteiras a cinzas.', delay: 0 },
      { text: 'Por onde passa, deixa para trás apenas ruínas, silêncio e histórias de horror.', delay: 2500 },
    ],
  },
  {
    duration: 5000,
    glow: 0.15,
    lines: [
      { text: 'Você é um viajante de passagem por Grimália, uma pequena vila que, até então, havia escapado da destruição.', delay: 0 },
    ],
  },
  {
    duration: 6000,
    glow: 0.45,
    lines: [
      { text: 'Mas, nesta manhã, uma terrível notícia se espalhou entre seus habitantes.', delay: 0 },
      { text: 'Grimália será a próxima.', delay: 2600, emphasis: true },
    ],
  },
  {
    duration: 6500,
    glow: 0.5,
    lines: [
      { text: 'Quando o sol desaparecer no horizonte, o dragão chegará.', delay: 0 },
      { text: 'Restam apenas algumas horas para se preparar.', delay: 2000 },
    ],
  },
  {
    duration: 7500,
    glow: 0.6,
    lines: [
      { text: 'Há pessoas a conhecer, ajuda a buscar e decisões a tomar.', delay: 0 },
      { text: 'Mas o tempo é curto, e nem todos os lugares poderão ser visitados.', delay: 1800 },
      { text: 'Escolha com cuidado.', delay: 3600, emphasis: true },
    ],
  },
  {
    duration: 0,
    glow: 0.75,
    lines: [
      { text: 'Será você capaz de mudar o destino de Grimália antes que tudo se transforme em cinzas?', delay: 0, emphasis: true },
    ],
  },
]

const motionQuery = '(prefers-reduced-motion: reduce)'
const speedFactors: Record<TextSpeed, number> = { Lenta: 1.25, Normal: 1, Rápida: 0.8 }

type PrologueProps = {
  textSpeed: TextSpeed
  onClickCapture: MouseEventHandler<HTMLDivElement>
  ready: boolean
  error: string
  onRetry: () => void
  onContinue: () => void
}

function Prologue({ textSpeed, onClickCapture, ready, error, onRetry, onContinue }: PrologueProps) {
  const region = useRef<HTMLDivElement>(null)
  const [buttonReady, setButtonReady] = useState(false)
  const [index, setIndex] = useState(0)
  const [exitDuration, setExitDuration] = useState(0)
  const [reducedMotion, setReducedMotion] = useState(() => window.matchMedia(motionQuery).matches)
  const moment = moments[index]
  const final = index === moments.length - 1
  const factor = speedFactors[textSpeed] ?? 1
  // Shorter fades leave more reading time without moving the dramatic pauses.
  const fadeFactor = textSpeed === 'Rápida' ? 0.6 : factor
  const fadeOut = 650 * fadeFactor

  useLayoutEffect(() => {
    region.current?.focus()
  }, [])

  useEffect(() => {
    const motion = window.matchMedia(motionQuery)
    function updateMotion() {
      setReducedMotion(motion.matches)
      setButtonReady(false)
      setExitDuration(0)
    }
    motion.addEventListener('change', updateMotion)
    return () => motion.removeEventListener('change', updateMotion)
  }, [])

  useEffect(() => {
    if (final || reducedMotion) return

    // Only one timer runs at a time, either for reading or for fading out.
    const timer = window.setTimeout(() => {
      if (exitDuration) {
        setIndex(index + 1)
        setExitDuration(0)
      } else {
        setExitDuration(current => current || fadeOut)
      }
    }, exitDuration || moment.duration * factor - fadeOut)

    return () => window.clearTimeout(timer)
  }, [index, final, reducedMotion, exitDuration, moment.duration, factor, fadeOut])

  function advance() {
    if (final || exitDuration) return
    if (reducedMotion) setIndex(index + 1)
    else setExitDuration(180)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (final || event.altKey || event.ctrlKey || event.metaKey) return
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    if (!event.repeat) advance()
  }

  const lighting = {
    '--glow': moment.glow,
    '--glow-delay': index === 2 ? `${moment.lines[1].delay * factor}ms` : '0ms',
  } as CSSProperties

  return (
    <div
      className="prologue"
      ref={region}
      role="region"
      tabIndex={0}
      aria-label="Introdução de Before the Ashes"
      aria-describedby="prologue-instructions"
      onKeyDown={handleKeyDown}
      onClick={advance}
      onClickCapture={onClickCapture}
      style={lighting}
    >
      <span id="prologue-instructions" hidden>
        {!final && 'Pressione Enter ou Espaço para avançar. '}
        Pressione Esc para voltar ao menu principal.
      </span>
      <div aria-live="polite" aria-atomic="true">
        <div
          key={index}
          className="prologue-moment"
          style={{ opacity: exitDuration ? 0 : 1, transitionDuration: `${exitDuration}ms` }}
        >
          {moment.lines.map(({ text, delay, emphasis }) => (
            <p
              key={text}
              className={emphasis ? 'emphasis' : undefined}
              style={{
                animationDelay: `${delay * factor}ms`,
                animationDuration: `${(emphasis ? 1100 : delay ? 800 : 900) * fadeFactor}ms`,
              }}
            >
              {text}
            </p>
          ))}
          {final && error && (buttonReady || reducedMotion) && <span role="alert">{error}</span>}
          {final && (
            <button
              type="button"
              className="menu-button"
              disabled={(!reducedMotion && !buttonReady) || (!ready && !error)}
              onAnimationEnd={() => setButtonReady(true)}
              onClick={error ? onRetry : onContinue}
              style={{ animationDelay: `${1700 * factor}ms`, animationDuration: `${800 * factor}ms` }}
            >
              {error ? 'Tentar novamente' : ready ? 'Começar' : 'Preparando partida…'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

export default Prologue
