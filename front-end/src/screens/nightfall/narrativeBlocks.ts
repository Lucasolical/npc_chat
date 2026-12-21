// Mede na mesma largura e tipografia do parágrafo visível. O índice pertence
// ao texto original, por isso mudar a resolução não reinicia a leitura.
export function blockEnd(text: string, start: number, probe: HTMLElement) {
  const remaining = text.slice(start)
  const paragraph = remaining.split(/\n\s*\n/, 1)[0]
  const maxHeight = Math.min(window.innerHeight * 0.8, window.innerHeight - 128)

  function fits(length: number) {
    probe.textContent = paragraph.slice(0, length)
    return probe.offsetHeight <= maxHeight
  }

  let length = paragraph.length
  if (!fits(length)) {
    let low = 0
    let high = length
    while (low + 1 < high) {
      const middle = Math.floor((low + high) / 2)
      if (fits(middle)) low = middle
      else high = middle
    }

    const visible = paragraph.slice(0, low)
    const sentence = visible.match(/^.*[.!?…][”"’»)]*(?=\s)/s)
    const word = visible.match(/^.*(?=\s)/s)
    // Só quebrar dentro de uma palavra quando ela própria exceder a tela.
    length = sentence?.[0].length || word?.[0].length || low
    if (!sentence && !word) {
      const graphemes = new Intl.Segmenter('pt-BR', { granularity: 'grapheme' })
      const last = graphemes.segment(paragraph).containing(low)
      if (last) length = last.index || last.segment.length
    }
  }
  probe.textContent = ''
  return start + length
}
