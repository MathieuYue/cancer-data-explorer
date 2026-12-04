import { useState } from 'react'
import countryPaths from './assets/countries.json'
import CountryMortalityTrend from './CountryMortalityTrend.jsx'
import { formatRate, mapYear, useCountryRates, years } from './countryRates.js'
import './CountryMap.css'

export default function CountryStats({ countryId, params }) {
  const country = countryPaths.find(({ id }) => id === countryId)

  const returnParams = new URLSearchParams(params)
  returnParams.delete('country')
  returnParams.delete('view')

  return (
    <section className="country-map country-stats" aria-labelledby="country-stats-heading">
      <a className="country-stats-link" href={`./?${returnParams}`}>Back to country map</a>
      {country ? (
        <CountryRates country={country} initialYear={mapYear(params)} initialType={params.get('type')} />
      ) : (
        <h2 id="country-stats-heading">Country or territory unavailable</h2>
      )}
    </section>
  )
}

function CountryRates({ country, initialYear, initialType }) {
  const [year, setYear] = useState(initialYear)
  const result = useCountryRates(year)
  const rows = result?.rows?.filter((row) => row.iso3_code === country.iso3) ?? []
  const ratesByType = new Map()

  for (const row of rows) {
    if (!ratesByType.has(row.type_id)) {
      ratesByType.set(row.type_id, { name: row.cancer_name })
    }
    ratesByType.get(row.type_id)[row.measure] = row.rate
  }

  const hasIncidence = rows.some((row) => row.measure === 'Incidence')

  return (
    <>
      <header>
        <h2 id="country-stats-heading">{rows[0]?.country_name ?? country.name}</h2>
        <p>Cancer rates per 100,000 people · All ages and both sexes</p>
      </header>

      <CountryMortalityTrend iso3={country.iso3} initialType={initialType} />

      <div className="map-filters">
        <label>
          Year
          <select value={year} onChange={(event) => setYear(Number(event.target.value))}>
            {years.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
      </div>

      {!result && <p role="status">Loading cancer rates…</p>}
      {result?.error && <p role="alert">Could not load cancer rates. {result.error}</p>}
      {result?.rows && !rows.length && <p role="status">No cancer rate data are available for this country in {year}.</p>}

      {rows.length > 0 && (
        <>
          {!hasIncidence && <p className="country-stats-note">Incidence rates are unavailable for {year}.</p>}
          <table>
            <caption>Cancer rates by type in {year}</caption>
            <thead>
              <tr>
                <th scope="col">Cancer type</th>
                <th scope="col">Mortality rate</th>
                <th scope="col">Incidence rate</th>
              </tr>
            </thead>
            <tbody>
              {[...ratesByType].map(([id, rate]) => (
                <tr key={id}>
                  <th scope="row">{rate.name}</th>
                  <td>{rate.Deaths == null ? 'No data' : formatRate.format(rate.Deaths)}</td>
                  <td>{rate.Incidence == null ? 'No data' : formatRate.format(rate.Incidence)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  )
}
