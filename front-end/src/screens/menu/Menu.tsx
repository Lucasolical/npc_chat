import { useEffect, useState, type MouseEvent } from 'react'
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
import './Menu.css'

type MenuState = 'main' | 'goodbye' | 'credits' | 'options'

function Menu() {
  const [menuState, setMenuState] = useState<MenuState>('main')
  const [selectedIndex, setSelectedIndex] = useState(0)
  const [settings, setSettings] = useState(loadSettings)
  const [storageError, setStorageError] = useState(false)
  const musicVolume = (settings.master / 100) * (settings.music / 100)
  const effectsVolume = (settings.master / 100) * (settings.effects / 100)
  const { stopMusic } = useMusic(menuMusic, musicVolume)
  const playClick = useSoundEffect(menuClick, effectsVolume)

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

  useEffect(() => {
    if (menuState !== 'credits') return

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenuState('main')
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [menuState])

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

  if (menuState === 'goodbye') return <Goodbye />

  const mainActions = [
    { label: 'Jogar', onClick: undefined },
    { label: 'Opções', onClick: () => setMenuState('options') },
    { label: 'Créditos', onClick: () => setMenuState('credits') },
    { label: 'Sair do jogo', onClick: exitGame },
  ]

  return (
    <div className="main-menu" onClickCapture={handleClickCapture}>
      <GameLogo />
      {mainActions.map(({ label, onClick }, index) => (
        <button
          key={label}
          type="button"
          className={selectedIndex === index ? 'selected' : undefined}
          onMouseEnter={() => setSelectedIndex(index)}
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
