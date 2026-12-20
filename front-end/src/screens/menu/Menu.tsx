import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent, type MouseEvent } from 'react'
import menuMusic from '../../assets/audio/music/winds-of-valor.ogg'
import menuClick from '../../assets/audio/sfx/menu-click.wav'
import Ember from '../../components/ember/Ember'
import GameLogo from '../../components/gamelogo/GameLogo'
import { useMusic } from '../../hooks/useMusic'
import { useSoundEffect } from '../../hooks/useSoundEffect'
import { loadSettings, saveSettings, type Settings } from '../../settings'
import Credits from '../credits/Credits'
import Goodbye from '../goodbye/Goodbye'
import Options from '../options/Options'
import Prologue from '../prologue/Prologue'
import './Menu.css'

const prologueMusic: string | null = import.meta.env.PROLOGUE_MUSIC
const menuClickVolumeMultiplier = 0.65

type MenuState = 'main' | 'goodbye' | 'credits' | 'options' | 'prologue'

function Menu() {
  const [menuState, setMenuState] = useState<MenuState>('main')
  const [selectedIndex, setSelectedIndex] = useState(0)
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const pointerOrigin = useRef<{ x: number, y: number } | null>(null)
  const [settings, setSettings] = useState(loadSettings)
  const [storageError, setStorageError] = useState(false)
  const musicVolume = (settings.master / 100) * (settings.music / 100)
  const effectsVolume = (settings.master / 100) * (settings.effects / 100)
  const currentMusic = menuState === 'prologue' && prologueMusic ? prologueMusic : menuMusic
  const { stopMusic } = useMusic(currentMusic, musicVolume)
  const playClick = useSoundEffect(menuClick, effectsVolume * menuClickVolumeMultiplier)

  function handleClickCapture(event: MouseEvent<HTMLDivElement>) {
    if (!(event.target instanceof Element)) return
    const button = event.target.closest('button')
    if (!button || button.matches(':disabled, [aria-disabled="true"]')) return

    void playClick()
  }

  function updateSettings(next: Settings) {
    setSettings(next)
    setStorageError(!saveSettings(next))
  }

  useLayoutEffect(() => {
    if (menuState === 'main') buttons.current[selectedIndex]?.focus()
  }, [menuState, selectedIndex])

  useEffect(() => {
    if (menuState !== 'credits' && menuState !== 'options' && menuState !== 'prologue') return

    function handleKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key !== 'Escape' || event.repeat || event.defaultPrevented) return
      // Some browsers deliver Escape to the page while still in fullscreen.
      if (document.fullscreenElement) {
        document.exitFullscreen().catch(error => console.warn('Unable to exit fullscreen', error))
        return
      }
      setMenuState('main')
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [menuState])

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

  function exitGame() {
    stopMusic()
    window.close()
    if (!window.closed) setMenuState('goodbye')
  }

  if (menuState === 'credits') {
    return <Credits onClickCapture={handleClickCapture} onBack={() => setMenuState('main')} />
  }

  if (menuState === 'options') {
    return (
      <Options
        onClickCapture={handleClickCapture}
        settings={settings}
        onSettingsChange={updateSettings}
        storageError={storageError}
        onBack={() => setMenuState('main')}
      />
    )
  }

  if (menuState === 'prologue') {
    return <Prologue textSpeed={settings.textSpeed} onClickCapture={handleClickCapture} />
  }

  if (menuState === 'goodbye') return <Goodbye />

  const mainActions = [
    { label: 'Jogar', onClick: () => setMenuState('prologue') },
    { label: 'Opções', onClick: () => setMenuState('options') },
    { label: 'Créditos', onClick: () => setMenuState('credits') },
    { label: 'Sair do jogo', onClick: exitGame },
  ]

  return (
    <div className="main-menu" onKeyDown={handleMenuKeyDown} onClickCapture={handleClickCapture}>
      <GameLogo />
      {mainActions.map(({ label, onClick }, index) => (
        <button
          key={label}
          type="button"
          className={selectedIndex === index ? 'selected' : undefined}
          ref={button => { buttons.current[index] = button }}
          onMouseMove={handleMouseMove}
          onPointerDown={event => event.currentTarget.focus()}
          onFocus={() => setSelectedIndex(index)}
          onClick={onClick}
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
