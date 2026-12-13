import { useEffect, useState } from 'react'
import { API_URL, client } from '../../api/client'

function App() {
  const [backend, setBackend] = useState('checking...')

  useEffect(() => {
    client
      .GET('/health')
      .then(({ data }) =>
        setBackend(data ? `${data.status} (database: ${data.database})` : 'unreachable'),
      )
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
