import { existsSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const prologueMusic = 'src/assets/audio/music/throne-of-storms.ogg'

export default defineConfig(({ command }) => {
  const localMusic = command === 'serve' && existsSync(new URL(prologueMusic, import.meta.url))

  return {
    plugins: [react()],
    server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
    define: {
      'import.meta.env.PROLOGUE_MUSIC': JSON.stringify(localMusic ? `/${prologueMusic}` : null),
    },
  }
})
