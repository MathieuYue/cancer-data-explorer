import { useEffect, useState } from 'react'

export default function App() {
  const [year, setYear] = useState(2023)
  const [result, setResult] = useState({ status: 'loading' })

  useEffect(() => {
    const controller = new AbortController()

    async function loadRanking() {
      setResult({ status: 'loading' })

      try {
        const response = await fetch(
          `/cancer/cancer-types/top-global?year=${year}&limit=10`,
          { signal: controller.signal },
        )
        if (!response.ok) {
          throw new Error(`Request failed (${response.status})`)
        }

        const rows = await response.json()
        setResult({ status: 'success', rows })
      } catch (error) {
        if (!controller.signal.aborted) {
          setResult({ status: 'error', message: error.message })
        }
      }
    }

    loadRanking()
    return () => controller.abort()
  }, [year])

  return (
    <main>
      <h1>Oncosaic</h1>
      <h2>Top cancer types by reported deaths</h2>

      <label>
        Year{' '}
        <select value={year} onChange={(event) => setYear(Number(event.target.value))}>
          <option value={2023}>2023</option>
          <option value={2010}>2010</option>
          <option value={2000}>2000</option>
        </select>
      </label>

      {result.status === 'loading' && <p>Loading rankings…</p>}
      {result.status === 'error' && <p role="alert">{result.message}</p>}

      {result.status === 'success' && (
        result.rows.length === 0 ? (
          <p>No data for {year}.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Cancer type</th><th>Deaths</th></tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.type_id ?? row.cancer_name}>
                  <td>{row.cancer_name}</td>
                  <td>{Number(row.global_deaths).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )
      )}
    </main>
  )
}