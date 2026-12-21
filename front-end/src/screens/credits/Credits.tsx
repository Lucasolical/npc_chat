import type { MouseEventHandler } from 'react'
import MenuScreen from '../../components/menuscreen/MenuScreen'
import './Credits.css'

type CreditsProps = {
  onClickCapture: MouseEventHandler<HTMLDivElement>
  onBack: () => void
}

function Credits({ onBack, onClickCapture }: CreditsProps) {
  return (
    <MenuScreen className="credits" title="Créditos" onClickCapture={onClickCapture} onBack={onBack}>
      <div className="credits-list">
        <section>
          <h2>DESENVOLVIMENTO</h2>
          <ul>
            <li>Felipe de Jesus Mendonça</li>
            <li>Letícia da Mata Neri Santa Isabel</li>
            <li>Lucas Oliveira Caldas</li>
            <li>Sofia Macêdo Costa</li>
          </ul>
        </section>

        <section>
          <h2>ARTE VISUAL</h2>
          <p>Letícia da Mata Neri Santa Isabel</p>
        </section>

        <section>
          <h2>TRILHA SONORA</h2>
          <ul>
            <li>Winds of Valor — AlkaKrab</li>
            <li>Throne of Storms — AlkaKrab</li>
          </ul>
        </section>

        <section>
          <h2>EFEITOS SONOROS</h2>
          <p>Normal Click — Breviceps</p>
        </section>

        <section>
          <h2>AGRADECIMENTO ESPECIAL</h2>
          <p>José Grimaldo da Silva Filho</p>
        </section>
      </div>
    </MenuScreen>
  )
}

export default Credits
