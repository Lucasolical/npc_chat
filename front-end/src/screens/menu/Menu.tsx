import { useLayoutEffect, useRef, useState } from 'react'
import type { KeyboardEvent, MouseEvent, MouseEventHandler } from 'react'
import Ember from '../../components/ember/Ember'
import GameLogo from '../../components/gamelogo/GameLogo'
import './Menu.css'

const mainActions = [
  { label: 'Jogar', action: 'prologue' },
  { label: 'Opções', action: 'options' },
  { label: 'Créditos', action: 'credits' },
  { label: 'Sair do jogo', action: 'goodbye' },
] as const

export type MenuAction = (typeof mainActions)[number]['action']

type MenuProps = {
  initialAction: MenuAction
  onOpen: (action: MenuAction) => void
  onClickCapture: MouseEventHandler<HTMLDivElement>
}

function Menu({ initialAction, onOpen, onClickCapture }: MenuProps) {
  const [selectedIndex, setSelectedIndex] = useState(
    () => mainActions.findIndex(item => item.action === initialAction),
  )
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const pointerOrigin = useRef<{ x: number, y: number } | null>(null)

  useLayoutEffect(() => {
    buttons.current[selectedIndex]?.focus()
  }, [selectedIndex])

  function handleMenuKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    pointerOrigin.current = null
    if (event.altKey || event.ctrlKey || event.metaKey) return
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return

    event.preventDefault()
    const direction = event.key === 'ArrowUp' ? -1 : 1
    const count = buttons.current.length
    buttons.current[(selectedIndex + direction + count) % count]?.focus()
  }

  function handleMouseMove(event: MouseEvent<HTMLButtonElement>) {
    const { clientX, clientY, movementX, movementY, currentTarget } = event
    // Ignore small pointer movements after keyboard navigation.
    pointerOrigin.current ??= { x: clientX - movementX, y: clientY - movementY }
    const { x, y } = pointerOrigin.current
    if (Math.hypot(clientX - x, clientY - y) < 4) return
    pointerOrigin.current = { x: clientX, y: clientY }
    if (document.activeElement !== currentTarget) currentTarget.focus()
  }

  return (
    <div className="main-menu" onKeyDown={handleMenuKeyDown} onClickCapture={onClickCapture}>
      <GameLogo />
      {mainActions.map(({ label, action }, index) => (
        <button
          key={action}
          type="button"
          className={selectedIndex === index ? 'selected' : undefined}
          ref={button => { buttons.current[index] = button }}
          onMouseMove={handleMouseMove}
          onPointerDown={event => event.currentTarget.focus()}
          onFocus={() => setSelectedIndex(index)}
          onClick={() => onOpen(action)}
        >
          <svg className="menu-ember" viewBox="139 0 22 36" aria-hidden="true" fill="currentColor">
            <Ember />
          </svg>
          {label}
        </button>
      ))}
    </div>
  )
}

export default Menu
