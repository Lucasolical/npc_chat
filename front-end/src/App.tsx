import { useEffect, useState, type MouseEvent } from 'react'
import { preload } from 'react-dom'
import villageMorning from './assets/village/village_morning.jpg'
import menuMusic from './assets/audio/music/winds-of-valor.ogg'
import menuClick from './assets/audio/sfx/menu-click.wav'
import { useMusic } from './hooks/useMusic'
import { useSoundEffect } from './hooks/useSoundEffect'
import { loadSettings, saveSettings, type Settings } from './settings'
import Credits from './screens/credits/Credits'
import Encounter from './screens/encounter/Encounter'
import Goodbye from './screens/goodbye/Goodbye'
import Menu, { type MenuAction } from './screens/menu/Menu'
import Options from './screens/options/Options'
import Prologue from './screens/prologue/Prologue'
import Village from './screens/village/Village'
import type { LocationId, VillageLocation } from './screens/village/locations'

const prologueMusic: string | null = import.meta.env.PROLOGUE_MUSIC
const menuClickVolumeMultiplier = 0.65

type Screen =
  | { type: 'main' | MenuAction }
  | { type: 'village'; initialFocus?: LocationId }
  | { type: 'encounter'; location: VillageLocation }

function previousScreen(screen: Screen): Screen {
  if (screen.type === 'encounter') {
    return { type: 'village', initialFocus: screen.location.id }
  }
  return { type: 'main' }
}

function App() {
  const [screen, setScreen] = useState<Screen>({ type: 'main' })
  const [lastAction, setLastAction] = useState<MenuAction>('prologue')
  const [settings, setSettings] = useState(loadSettings)
  const [storageError, setStorageError] = useState(false)
  const musicVolume = (settings.master / 100) * (settings.music / 100)
  const effectsVolume = (settings.master / 100) * (settings.effects / 100)
  const storyScreen = screen.type === 'prologue' || screen.type === 'village' || screen.type === 'encounter'
  const currentMusic = storyScreen && prologueMusic ? prologueMusic : menuMusic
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

  useEffect(() => {
    if (screen.type === 'main' || screen.type === 'goodbye') return

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key !== 'Escape' || event.repeat || event.defaultPrevented) return
      // Some browsers deliver Escape to the page while still in fullscreen.
      if (document.fullscreenElement) {
        document.exitFullscreen().catch(error => console.warn('Unable to exit fullscreen', error))
        return
      }
      setScreen(previousScreen)
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [screen])

  function openScreen(action: MenuAction) {
    if (action === 'goodbye') {
      stopMusic()
      window.close()
      if (window.closed) return
    }
    setLastAction(action)
    setScreen({ type: action })
  }

  function openEncounter(location: VillageLocation) {
    void playClick()
    setScreen({ type: 'encounter', location })
  }

  function renderScreen() {
    switch (screen.type) {
      case 'main':
        return <Menu initialAction={lastAction} onOpen={openScreen} onClickCapture={handleClickCapture} />
      case 'credits':
        return <Credits onClickCapture={handleClickCapture} onBack={() => setScreen({ type: 'main' })} />
      case 'options':
        return (
          <Options
            onClickCapture={handleClickCapture}
            settings={settings}
            onSettingsChange={updateSettings}
            storageError={storageError}
            onBack={() => setScreen({ type: 'main' })}
          />
        )
      case 'prologue':
        preload(villageMorning, { as: 'image' })
        return (
          <Prologue
            textSpeed={settings.textSpeed}
            onClickCapture={handleClickCapture}
            onContinue={() => setScreen({ type: 'village' })}
          />
        )
      case 'village':
        return <Village initialFocus={screen.initialFocus} onSelect={openEncounter} />
      case 'encounter':
        return (
          <Encounter
            location={screen.location}
            onClickCapture={handleClickCapture}
            onBack={() => setScreen(previousScreen)}
          />
        )
      case 'goodbye':
        return <Goodbye />
    }
  }

  return <main>{renderScreen()}</main>
}

export default App
