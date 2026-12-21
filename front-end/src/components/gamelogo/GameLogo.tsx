import Ember from '../ember/Ember'
import './GameLogo.css'

function GameLogo() {
  return (
    <h1 className="game-title" lang="en">
      Before the <span>Ashes</span>
      <svg viewBox="0 0 300 36" aria-hidden="true" fill="currentColor">
        <path d="M0 21 120 19 132 21 120 23Z M300 21 180 19 168 21 180 23Z" />
        <path d="M98 21Q125 21 137 12Q129 22 98 21 M202 21Q175 21 163 12Q171 22 202 21" />
        <path d="M132 21 137 18 140 21 137 24Z M168 21 163 18 160 21 163 24Z" />
        <Ember />
      </svg>
    </h1>
  )
}

export default GameLogo
