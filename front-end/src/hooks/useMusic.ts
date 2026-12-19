import { useEffect, useRef } from 'react'

export function useMusic(source: string, volume: number) {
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const stopRef = useRef<(() => void) | null>(null)

  useEffect(() => {
    if (!audioRef.current) audioRef.current = new Audio()
    audioRef.current.volume = volume
  }, [volume])

  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return

    const controller = new AbortController()
    const { signal } = controller
    audio.loop = true
    audio.src = source

    const play = async () => {
      if (signal.aborted || !audio.paused) return

      try {
        await audio.play()
        controller.abort()
      } catch (error) {
        if (signal.aborted) return
        if (error instanceof DOMException && error.name === 'NotAllowedError') {
          window.addEventListener('pointerdown', play, { signal })
          window.addEventListener('click', play, { signal })
          window.addEventListener('keydown', play, { signal })
        } else {
          console.error('Unable to play music', error)
        }
      }
    }

    const stop = () => {
      controller.abort()
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
      stopRef.current = null
    }

    stopRef.current = stop
    // Skip playback if StrictMode cleans up this effect immediately.
    queueMicrotask(play)
    return stop
  }, [source])

  return { stopMusic: () => stopRef.current?.() }
}
