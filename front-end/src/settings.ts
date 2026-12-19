const storageKey = 'npc-chat.options'
export const defaults = { master: 80, music: 60, effects: 80, textSpeed: 'Normal' }
export type Settings = typeof defaults

export const volumes = [
  { key: 'master', label: 'Volume geral' },
  { key: 'music', label: 'Volume da música' },
  { key: 'effects', label: 'Volume dos efeitos sonoros' },
] as const
export const speeds = ['Lenta', 'Normal', 'Rápida']

export function loadSettings() {
  const settings = { ...defaults }
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) ?? 'null')
    for (const { key } of volumes) {
      const value = saved?.[key]
      if (Number.isInteger(value) && value >= 0 && value <= 100) {
        settings[key] = value
      }
    }
    if (speeds.includes(saved?.textSpeed)) settings.textSpeed = saved.textSpeed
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
