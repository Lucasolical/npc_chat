const storageKey = 'npc-chat.options'

export const speeds = ['Lenta', 'Normal', 'Rápida'] as const
export type TextSpeed = (typeof speeds)[number]

export type Settings = {
  master: number
  music: number
  effects: number
  textSpeed: TextSpeed
}

export const defaults: Settings = { master: 80, music: 60, effects: 80, textSpeed: 'Normal' }

export const volumes = [
  { key: 'master', label: 'Volume geral' },
  { key: 'music', label: 'Volume da música' },
  { key: 'effects', label: 'Volume dos efeitos sonoros' },
] as const

function isSettingsObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export function loadSettings(): Settings {
  const settings = { ...defaults }
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? 'null')
    if (!isSettingsObject(saved)) return settings

    for (const { key } of volumes) {
      const value = saved[key]
      if (typeof value === 'number' && Number.isInteger(value) && value >= 0 && value <= 100) {
        settings[key] = value
      }
    }
    settings.textSpeed = speeds.find(speed => speed === saved.textSpeed) ?? defaults.textSpeed
  } catch {
    return defaults
  }
  return settings
}

export function saveSettings(settings: Settings) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(settings))
    return true
  } catch {
    return false
  }
}
