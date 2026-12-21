import { useLayoutEffect, useRef, type MouseEventHandler } from 'react'
import './Nightfall.css'

type NightfallProps = {
  onBack: () => void
  onClickCapture: MouseEventHandler<HTMLDivElement>
}

export default function Nightfall({ onBack, onClickCapture }: NightfallProps) {
  const title = useRef<HTMLHeadingElement>(null)
  useLayoutEffect(() => {
    title.current?.focus()
  }, [])

  return (
    <div className="nightfall" onClickCapture={onClickCapture}>
      <h1 tabIndex={-1} ref={title}>A noite chegou.</h1>
      <p>O dragão se aproxima.</p>
      <button type="button" onClick={onBack}>Voltar ao menu</button>
    </div>
  )
}
