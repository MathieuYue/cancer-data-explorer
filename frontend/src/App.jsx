import { useEffect, useState } from 'react'
import CountryMap from './CountryMap.jsx'
import CountryStats from './CountryStats.jsx'
import { DashboardIcon } from './ExplorerHome.jsx'
import { ClinicalTrials, CorrelationAnalysis, MortalityAnalysis, MortalityTrends, RegionalRankings, WorldBankIndicators } from './ApiDemoPages.jsx'
import { years } from './countryRates.js'

const views = [
  { id: 'rankings', title: 'Mortality Rankings', Page: MortalityRankings },
  { id: 'trends', title: 'Mortality Trends', Page: MortalityTrends },
  { id: 'analysis', title: 'Mortality Analysis', Page: MortalityAnalysis },
  { id: 'correlation', title: 'Correlation Analysis', Page: CorrelationAnalysis },
  { id: 'regions', title: 'Regional Rankings', Page: RegionalRankings },
  { id: 'indicators', title: 'World Bank Indicators', Page: WorldBankIndicators },
  { id: 'trials', title: 'Clinical Trials', Page: ClinicalTrials },
]

export default function App() {
  const params = new URLSearchParams(window.location.search)
  const view = views.find(({ id }) => id === params.get('view'))
  const Page = view?.Page
  const countryId = params.get('country')

  const isHome = !Page && !countryId

  return (
    <>
      <header className="app-header">
        <div className="site-shell header-content">
          <a className="site-brand" href="./" aria-label="Oncosaic: World Cancer Statistics Dashboard"><DashboardIcon />Oncosaic</a>
          <nav aria-label="Main navigation">
            <a href="./" aria-current={isHome ? 'page' : undefined}>Global Map</a>
            {views.map(({ id, title }) => (
              <a key={id} href={`?view=${id}`} aria-current={view?.id === id ? 'page' : undefined}>{title}</a>
            ))}
          </nav>
        </div>
      </header>
      <main className={isHome ? 'map-home' : 'site-shell subpage'}>
        {Page ? <Page tab={params.get('tab')} /> : countryId
          ? <CountryStats countryId={countryId} params={params} />
          : <CountryMap params={params} />}
      </main>
    </>
  )
}

function MortalityRankings() {
  const [year, setYear] = useState(years[0])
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
    <section className="country-map country-stats mortality-rankings" aria-labelledby="rankings-heading">
      <h2 id="rankings-heading">Top cancer types by reported deaths</h2>

      <div className="map-filters">
        <label>
          Year
          <select value={year} onChange={(event) => setYear(Number(event.target.value))}>
            {years.map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
      </div>

      {result.status === 'loading' && <p>Loading rankings…</p>}
      {result.status === 'error' && <p role="alert">{result.message}</p>}

      {result.status === 'success' && (
        result.rows.length === 0 ? (
          <p>No data for {year}.</p>
        ) : (
          <table>
            <thead>
              <tr><th scope="col">Cancer type</th><th scope="col">Deaths</th></tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.type_id ?? row.cancer_name}>
                  <th scope="row">{row.cancer_name}</th>
                  <td>{row.global_deaths == null ? 'No data' : Number(row.global_deaths).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )
      )}
    </section>
  )
}
