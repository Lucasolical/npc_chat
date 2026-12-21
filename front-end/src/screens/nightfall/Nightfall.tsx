import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, MouseEventHandler } from 'react'
import type { Ending } from '../../services/gameApi'
import type { TextSpeed } from '../../settings'
import { blockEnd } from './narrativeBlocks'
import './Nightfall.css'

type NightfallProps = {
  ending: Ending | null
  partialNarrative: string
  textSpeed: TextSpeed
  onBack: () => void
  onClickCapture: MouseEventHandler<HTMLDivElement>
}

const speedFactors: Record<TextSpeed, number> = { Lenta: 1.25, Normal: 1, Rápida: 0.8 }
const motionQuery = '(prefers-reduced-motion: reduce)'

type ReadingProps = {
  text: string
  complete: boolean
  pace: number
  onFinish: () => void
}

function Reading({ text, complete, pace, onFinish }: ReadingProps) {
  const region = useRef<HTMLDivElement>(null)
  const probe = useRef<HTMLParagraphElement>(null)
  const [visibleStart, setVisibleStart] = useState(-1)
  const [start, setStart] = useState(0)
  const [end, setEnd] = useState(0)
  const [exit, setExit] = useState<{ next: number; last: boolean } | null>(null)

  useLayoutEffect(() => {
    region.current?.focus({ preventScroll: true })
  }, [start])

  useEffect(() => {
    const delay = (start === 0 ? 1100 : 500) * pace
    const timer = window.setTimeout(() => setVisibleStart(start), delay)
    return () => window.clearTimeout(timer)
  }, [start, pace])

  useLayoutEffect(() => {
    if (exit || !probe.current || !region.current) return
    function measure() {
      if (probe.current) setEnd(blockEnd(text, start, probe.current))
    }
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(region.current)
    document.fonts.addEventListener('loadingdone', measure)
    return () => {
      observer.disconnect()
      document.fonts.removeEventListener('loadingdone', measure)
    }
  }, [text, start, exit])

  useEffect(() => {
    if (!exit) return
    const timer = window.setTimeout(() => {
      if (exit.last) onFinish()
      else {
        setStart(exit.next)
        setExit(null)
      }
    }, (exit.last ? 1150 : 350) * pace)
    return () => window.clearTimeout(timer)
  }, [exit, pace, onFinish])

  const rest = text.slice(end).trimStart()
  const canAdvance = (!pace || visibleStart === start) && !exit && end > start && (complete || !!rest)

  function advance() {
    if (!canAdvance || window.getSelection()?.toString()) return
    setExit({ next: text.length - rest.length, last: !rest })
  }

  function handleKey(event: KeyboardEvent<HTMLDivElement>) {
    if (event.altKey || event.ctrlKey || event.metaKey) return
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    if (!event.repeat) advance()
  }

  return (
    <div
      ref={region}
      className="nightfall-reading"
      role="region"
      aria-label="Narrativa final"
      tabIndex={-1}
      onKeyDown={handleKey}
      onClick={advance}
    >
      <p className="nightfall-probe" ref={probe} aria-hidden="true" />
      <div key={start} className="nightfall-block" data-exit={exit ? (exit.last ? 'final' : 'next') : undefined}>
        <p className="nightfall-story" aria-live="polite" aria-busy={!canAdvance && !exit}>
          {text.slice(start, end)}
        </p>
        {canAdvance && (
          <button type="button" className="nightfall-advance" aria-label="Avançar" />
        )}
      </div>
    </div>
  )
}

export default function Nightfall({
  ending, partialNarrative, textSpeed, onBack, onClickCapture,
}: NightfallProps) {
  const region = useRef<HTMLDivElement>(null)
  const [reduced, setReduced] = useState(() => window.matchMedia(motionQuery).matches)
  const [introDone, setIntroDone] = useState(false)
  const [reveal, setReveal] = useState(false)
  const finish = useCallback(() => setReveal(true), [])
  const [buttonReady, setButtonReady] = useState(false)
  const pace = reduced ? 0 : speedFactors[textSpeed]
  const text = (ending?.narrative || partialNarrative).trimStart()
  const reading = (reduced || introDone) && !!text
  const replaced = ending?.narrative && !ending.narrative.startsWith(partialNarrative.trim())

  useLayoutEffect(() => {
    region.current?.focus()
  }, [reveal])

  useEffect(() => {
    const motion = window.matchMedia(motionQuery)
    function skipMotion() {
      if (motion.matches) setReduced(true)
    }
    motion.addEventListener('change', skipMotion)
    const timer = window.setTimeout(() => setIntroDone(true), 2300 * pace)
    return () => {
      window.clearTimeout(timer)
      motion.removeEventListener('change', skipMotion)
    }
  }, [pace])

  useEffect(() => {
    if (!ending || reveal) return
    function keepReading(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape' && !document.fullscreenElement) event.preventDefault()
    }
    document.addEventListener('keydown', keepReading)
    return () => document.removeEventListener('keydown', keepReading)
  }, [ending, reveal])

  useEffect(() => {
    if (!reveal || reduced) return
    const timer = window.setTimeout(() => setButtonReady(true), 3100 * pace)
    return () => window.clearTimeout(timer)
  }, [reveal, pace, reduced])

  return (
    <div
      ref={region}
      className="nightfall"
      data-outcome={reveal && ending ? (ending.victory ? 'victory' : 'defeat') : undefined}
      style={{ '--pace': pace } as CSSProperties}
      role="region"
      aria-label="Desfecho da partida"
      tabIndex={-1}
      onClickCapture={reveal || !ending ? onClickCapture : undefined}
    >
      {!ending ? (
        <div>
          <p role="alert">Não foi possível recuperar o desfecho.</p>
          <button onClick={onBack}>Voltar ao menu</button>
        </div>
      ) : reveal ? (
        <>
          {!reduced && (
            <div className="nightfall-embers" aria-hidden="true">
              {Array.from({ length: ending.victory ? 12 : 9 }, (_, i) => (
                <i key={i} style={{ '--i': i } as CSSProperties} />
              ))}
            </div>
          )}
          <div className="nightfall-outcome" aria-live="polite" aria-atomic="true">
            <h1>{ending.title}</h1>
            <p>{ending.victory ? 'Vitória' : 'Derrota'}</p>
            <button
              type="button"
              disabled={!reduced && !buttonReady}
              onAnimationEnd={() => setButtonReady(true)}
              onClick={onBack}
            >
              Voltar ao menu
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="nightfall-intro" aria-hidden={reading}>A noite chegou.</p>
          {reading && (
            <Reading
              key={replaced ? 'fallback' : 'stream'}
              text={text}
              complete={!!ending.narrative}
              pace={pace}
              onFinish={finish}
            />
          )}
        </>
      )}
    </div>
  )
}
