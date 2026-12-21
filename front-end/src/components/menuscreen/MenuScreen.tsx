import type { MouseEventHandler, ReactNode } from 'react'
import Ember from '../ember/Ember'
import './MenuScreen.css'

type MenuScreenProps = {
  title: string
  className: string
  children: ReactNode
  onClickCapture: MouseEventHandler<HTMLDivElement>
  onBack: () => void
}

function MenuScreen({ title, className, children, onClickCapture, onBack }: MenuScreenProps) {
  return (
    <div className={`menu-screen ${className}`} onClickCapture={onClickCapture}>
      <h1>
        {title}
        <svg viewBox="40 0 220 36" aria-hidden="true" fill="currentColor">
          <path d="M40 21 124 19 136 21 124 23Z M260 21 176 19 164 21 176 23Z" />
          <Ember />
        </svg>
      </h1>
      {children}
      <button type="button" className="menu-button back-button" onClick={onBack}>
        <svg className="menu-ember" viewBox="139 0 22 36" aria-hidden="true" fill="currentColor">
          <Ember />
        </svg>
        Voltar
      </button>
    </div>
  )
}

export default MenuScreen
