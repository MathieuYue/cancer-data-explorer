import { useEffect, useState } from 'react'

export function useApiRows(url) {
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (!url) return

    const controller = new AbortController()

    async function loadRows() {
      try {
        const response = await fetch(url, { signal: controller.signal })
        if (!response.ok) throw new Error(`Request failed (${response.status})`)
        const rows = await response.json()
        if (!controller.signal.aborted) setResult({ url, rows })
      } catch (error) {
        if (!controller.signal.aborted) setResult({ url, error: error.message })
      }
    }

    loadRows()
    return () => controller.abort()
  }, [url])

  return result?.url === url ? result : null
}
