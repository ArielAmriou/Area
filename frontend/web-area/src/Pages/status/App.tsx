import { useEffect, useState } from 'react'
import { API_URL, getHealth } from '../../api'

function App() {
  const [backend, setBackend] = useState('checking...')

  useEffect(() => {
    getHealth()
      .then((health) => setBackend(`${health.status} (database: ${health.database})`))
      .catch(() => setBackend('unreachable'))
  }, [])

  return (
    <>
      <h1>AREA</h1>
      <p>
        Backend ({API_URL}): {backend}
      </p>
    </>
  )
}

export default App
