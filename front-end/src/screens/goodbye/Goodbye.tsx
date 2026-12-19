import GameLogo from '../../components/gamelogo/GameLogo'
import './Goodbye.css'

function Goodbye() {
  return (
    <div className="goodbye">
      <GameLogo />
      <p role="status">Você pode fechar esta aba manualmente.</p>
    </div>
  )
}

export default Goodbye
