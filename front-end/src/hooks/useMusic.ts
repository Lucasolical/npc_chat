import { useEffect, useRef } from 'react'

const fadeOutMs = 600
const fadeInMs = 900

export function useMusic(source: string, volume: number) {
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const volumeRef = useRef(volume)
  const gainRef = useRef(1)
  const stopRef = useRef<(() => void) | null>(null)

  useEffect(() => {
    volumeRef.current = volume
    if (audioRef.current) audioRef.current.volume = volume * gainRef.current
  }, [volume])

  useEffect(() => {
    const audio = new Audio()
    audio.loop = true
    audioRef.current = audio
    return () => {
      stopRef.current?.()
      audioRef.current = null
    }
  }, [])

  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return

    const controller = new AbortController()
    const { signal } = controller
    let frame = 0
    const switching = Boolean(audio.src)

    const setGain = (gain: number) => {
      gainRef.current = gain
      audio.volume = volumeRef.current * gain
    }

    function fadeTo(target: number, duration: number, onEnd?: () => void) {
      const from = gainRef.current
      const start = performance.now()
      function step() {
        const progress = Math.min((performance.now() - start) / duration, 1)
        const eased = (1 - Math.cos(Math.PI * progress)) / 2
        setGain(from + (target - from) * eased)
        if (progress < 1) frame = requestAnimationFrame(step)
        else onEnd?.()
      }
      frame = requestAnimationFrame(step)
    }

    const play = async () => {
      if (signal.aborted || !audio.paused) return
      try {
        await audio.play()
        if (signal.aborted) return
        window.removeEventListener('pointerdown', play)
        window.removeEventListener('click', play)
        window.removeEventListener('keydown', play)
        if (switching) fadeTo(1, fadeInMs)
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

    const startTrack = () => {
      if (signal.aborted) return
      audio.pause()
      setGain(switching ? 0 : 1)
      audio.src = source
      void play()
    }

    const cancelTransition = () => {
      controller.abort()
      cancelAnimationFrame(frame)
    }

    stopRef.current = () => {
      cancelTransition()
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
      stopRef.current = null
    }

    if (switching && !audio.paused && audio.volume > 0) fadeTo(0, fadeOutMs, startTrack)
    else queueMicrotask(startTrack)

    // Keep the outgoing track alive for the next effect's fade-out.
    return cancelTransition
  }, [source])

  return { stopMusic: () => stopRef.current?.() }
}
