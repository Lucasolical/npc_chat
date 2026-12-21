import { useEffect, useEffectEvent, useRef, useState, type MouseEvent } from 'react'
import { preload } from 'react-dom'
import menuMusic from './assets/audio/music/winds-of-valor.ogg'
import menuClick from './assets/audio/sfx/menu-click.wav'
import GameStatus from './components/gamestatus/GameStatus'
import { useGame } from './hooks/useGame'
import Nightfall from './screens/nightfall/Nightfall'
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
import { locations } from './screens/village/locations'
import { villageImages } from './screens/village/villageImages'

const prologueMusic: string | null = import.meta.env.PROLOGUE_MUSIC
const menuClickVolumeMultiplier = 0.65

type Screen = 'main' | MenuAction | 'game'

function App() {
  const [screen, setScreen] = useState<Screen>('main')
  const encounter = useRef<HTMLDivElement>(null)
  const game = useGame(fadeOutEncounter)
  const [previousImage, setPreviousImage] = useState<string | null>(null)
  const [lastAction, setLastAction] = useState<MenuAction>('prologue')
  const [settings, setSettings] = useState(loadSettings)
  const [storageError, setStorageError] = useState(false)
  const musicVolume = (settings.master / 100) * (settings.music / 100)
  const effectsVolume = (settings.master / 100) * (settings.effects / 100)
  const storyScreen = screen === 'prologue' || screen === 'game'
  const currentMusic = storyScreen && prologueMusic ? prologueMusic : menuMusic
  const { stopMusic } = useMusic(currentMusic, musicVolume)
  const playClick = useSoundEffect(menuClick, effectsVolume * menuClickVolumeMultiplier)

  async function fadeOutEncounter() {
    const scene = encounter.current
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
    if (!scene || reduced.matches) return

    scene.querySelector<HTMLDialogElement>('dialog[open]')?.close()
    scene.inert = true
    const fade = scene.animate({ opacity: [1, 0] }, { duration: 500, easing: 'ease-in', fill: 'forwards' })
    const finish = () => fade.finish()
    reduced.addEventListener('change', finish)
    try {
      await fade.finished
    } catch {
      // Cancelar a animação não deve impedir uma saída já confirmada.
    } finally {
      reduced.removeEventListener('change', finish)
    }
  }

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

  function returnToMenu() {
    game.leave()
    setPreviousImage(null)
    setScreen('main')
  }

  const handleEscape = useEffectEvent((event: KeyboardEvent) => {
    if (event.key !== 'Escape' || event.repeat || event.defaultPrevented) return
    if (screen === 'main' || screen === 'goodbye') return
    if (document.fullscreenElement) {
      event.preventDefault()
      document.exitFullscreen().catch(error => console.warn('Unable to exit fullscreen', error))
      return
    }
    if (document.querySelector('dialog[open]')) return
    if (screen === 'game' && (game.busy || game.state?.activeNpcId)) return
    if (game.state?.ending && !game.state.ending.narrative) return
    returnToMenu()
  })

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      handleEscape(event)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  function openScreen(action: MenuAction) {
    if (action === 'goodbye') {
      stopMusic()
      window.close()
      if (window.closed) return
    }
    setLastAction(action)
    if (action === 'prologue') void game.start()
    setScreen(action)
  }

  function renderScreen() {
    switch (screen) {
      case 'main':
        return <Menu initialAction={lastAction} onOpen={openScreen} onClickCapture={handleClickCapture} />
      case 'credits':
        return <Credits onClickCapture={handleClickCapture} onBack={() => setScreen('main')} />
      case 'options':
        return (
          <Options
            onClickCapture={handleClickCapture}
            settings={settings}
            onSettingsChange={updateSettings}
            storageError={storageError}
            onBack={() => setScreen('main')}
          />
        )
      case 'prologue':
        for (const image of Object.values(villageImages)) preload(image, { as: 'image' })
        return (
          <Prologue
            textSpeed={settings.textSpeed}
            onClickCapture={handleClickCapture}
            ready={!!game.state}
            error={game.error}
            onRetry={game.start}
            onContinue={() => setScreen('game')}
          />
        )
      case 'game': {
        const state = game.state
        if (!state) return null
        if (state.nightfall || state.period === 'noite') {
          return (
            <Nightfall
              ending={state.ending}
              partialNarrative={game.partialNarrative}
              textSpeed={settings.textSpeed}
              onBack={returnToMenu}
              onClickCapture={handleClickCapture}
            />
          )
        }
        const image = villageImages[state.period]
        const location = locations.find(place => place.npcId === state.activeNpcId)
        return (
          <div
            key={location?.id ?? 'village'}
            ref={location ? encounter : null}
            className={!location && previousImage ? 'village-entry' : undefined}
            onClickCapture={handleClickCapture}
          >
            {location ? (
              <Encounter location={location} game={game} />
            ) : (
              <Village
                key={state.period}
                state={state}
                image={image}
                previousImage={previousImage}
                blocked={game.busy || game.needsSync}
                onSelect={place => {
                  setPreviousImage(image)
                  void playClick()
                  void game.visit(place.npcId)
                }}
              />
            )}
            <GameStatus game={game} state={state} onBack={returnToMenu} />
          </div>
        )
      }
      case 'goodbye':
        return <Goodbye />
    }
  }

  return <main>{renderScreen()}</main>
}

export default App
