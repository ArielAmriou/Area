import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { API_URL, client } from '../../api/client'

function App() {
  const { t } = useTranslation()
  // undefined while checking, null when unreachable.
  const [health, setHealth] = useState<{ status: string; database: string } | null | undefined>(undefined)

  useEffect(() => {
    client
      .GET('/health')
      .then(({ data }) => setHealth(data ? { status: data.status, database: data.database } : null))
      .catch(() => setHealth(null))
  }, [])

  return (
    <>
      <h1>AREA</h1>
      <p>
        {t('status.backend', {
          url: API_URL,
          state:
            health === undefined
              ? t('status.checking')
              : health === null
                ? t('status.unreachable')
                : t('status.healthy', health),
        })}
      </p>
    </>
  )
}

export default App
