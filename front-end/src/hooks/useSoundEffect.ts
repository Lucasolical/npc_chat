import { useEffect, useRef } from 'react'

export function useSoundEffect(source: string, volume: number) {
  const audioRef = useRef<HTMLAudioElement | null>(null)

  useEffect(() => {
    if (!audioRef.current) audioRef.current = new Audio()
    const audio = audioRef.current
    audio.preload = 'auto'
    audio.src = source

    return () => {
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
    }
  }, [source])

  useEffect(() => {
    if (audioRef.current) audioRef.current.volume = volume
  }, [volume])

  return async function playSound() {
    const audio = audioRef.current
    if (!audio || audio.volume === 0) return

    try {
      audio.currentTime = 0
      await audio.play()
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      console.warn('Unable to play sound effect', error)
    }
  }
}
