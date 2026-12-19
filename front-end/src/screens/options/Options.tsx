import { useEffect, useState, type CSSProperties, type MouseEventHandler } from 'react'
import MenuScreen from '../../components/menuscreen/MenuScreen'
import { defaults, speeds, volumes, type Settings } from '../../settings'
import './Options.css'

type OptionsProps = {
  onClickCapture: MouseEventHandler<HTMLDivElement>
  settings: Settings
  onSettingsChange: (settings: Settings) => void
  storageError: boolean
  onBack: () => void
}

type SelectorProps = {
  label: string
  value: string
  onStep: (direction: number) => void
}

function Selector({ label, value, onStep }: SelectorProps) {
  return (
    <div className="option-row" role="group" aria-label={label}>
      <span>{label}</span>
      <div className="option-selector">
        <button type="button" className="menu-button" aria-label={`${label} anterior`}
          onClick={() => onStep(-1)} />
        <span aria-live="polite">{value}</span>
        <button type="button" className="menu-button" aria-label={`${label} seguinte`}
          onClick={() => onStep(1)} />
      </div>
    </div>
  )
}

function Options({ settings, onSettingsChange, storageError, onBack, onClickCapture }: OptionsProps) {
  const [fullscreen, setFullscreen] = useState(Boolean(document.fullscreenElement))
  const [fullscreenError, setFullscreenError] = useState(false)

  useEffect(() => {
    function syncFullscreen() {
      setFullscreen(Boolean(document.fullscreenElement))
      setFullscreenError(false)
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key !== 'Escape' || event.repeat) return
      if (document.fullscreenElement) {
        toggleFullscreen()
      } else {
        onBack()
      }
    }

    document.addEventListener('fullscreenchange', syncFullscreen)
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('fullscreenchange', syncFullscreen)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [onBack])

  async function toggleFullscreen() {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen()
      } else {
        await document.documentElement.requestFullscreen()
      }
    } catch {
      setFullscreenError(true)
    }
  }

  function changeSpeed(direction: number) {
    const index = speeds.indexOf(settings.textSpeed)
    const textSpeed = speeds[(index + direction + speeds.length) % speeds.length]
    onSettingsChange({ ...settings, textSpeed })
  }

  function restoreDefaults() {
    onSettingsChange(defaults)
    setFullscreenError(false)
    if (document.fullscreenElement) toggleFullscreen()
  }

  return (
    <MenuScreen className="options" title="Opções" onClickCapture={onClickCapture} onBack={onBack}>
      <div className="options-panel">
        <section>
          <h2>ÁUDIO</h2>
          {volumes.map(({ key, label }) => (
            <label key={key} className="option-row">
              {label}
              <span className="volume-control">
                <span className="volume-slider" style={{ '--level': `${settings[key]}%` } as CSSProperties}>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={settings[key]}
                    aria-valuetext={`${settings[key]}%`}
                    onChange={event => onSettingsChange({ ...settings, [key]: event.target.valueAsNumber })}
                  />
                </span>
                <span className="volume-value" aria-hidden="true">{settings[key]}%</span>
              </span>
            </label>
          ))}
        </section>

        <section>
          <h2>EXIBIÇÃO</h2>
          <Selector label="Tela cheia" value={fullscreen ? 'Ativado' : 'Desativado'}
            onStep={toggleFullscreen} />
          {fullscreenError && <p role="alert">Não foi possível alterar a tela cheia.</p>}
        </section>

        <section>
          <h2>JOGABILIDADE</h2>
          <Selector label="Velocidade do texto" value={settings.textSpeed} onStep={changeSpeed} />
        </section>

        <button type="button" className="menu-button restore-defaults" onClick={restoreDefaults}>
          Restaurar configurações padrão
        </button>
        {storageError && <p role="alert">Não foi possível salvar as preferências no navegador.</p>}
      </div>
    </MenuScreen>
  )
}

export default Options
