import { useState } from 'react'
import countryPaths from './assets/countries.json'
import CountryMortalityTrend from './CountryMortalityTrend.jsx'
import { formatRate, mapYear, useCountryRates, years } from './countryRates.js'
import './CountryMap.css'

const mortalityColumns = [
  { key: 'rate', label: 'Mortality Rate', format: formatRate },
  { key: 'death_count', label: 'Number', format: new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }) },
  { key: 'death_share', label: 'Percent', format: new Intl.NumberFormat(undefined, { style: 'percent', maximumFractionDigits: 2 }) },
]

export default function CountryStats({ countryId, params }) {
  const country = countryPaths.find(({ id }) => id === countryId)

  const returnParams = new URLSearchParams(params)
  returnParams.delete('country')
  returnParams.delete('view')
  const mapType = returnParams.get('mapType')
  if (mapType) returnParams.set('type', mapType)
  returnParams.delete('mapType')

  return (
    <section className="country-map country-stats" aria-labelledby="country-stats-heading">
      <a className="country-stats-link" href={`./?${returnParams}`}>Back to country map</a>
      {country ? (
        <CountryRates country={country} initialYear={mapYear(params)} />
      ) : (
        <h2 id="country-stats-heading">Country or territory unavailable</h2>
      )}
    </section>
  )
}

function CountryRates({ country, initialYear }) {
  const [year, setYear] = useState(initialYear)
  const [type, setType] = useState('all')
  const result = useCountryRates(year)
  const countryRows = result?.rows?.filter((row) => row.iso3_code === country.iso3) ?? []
  const rows = countryRows.filter((row) => row.measure === 'Deaths' && (
    type === 'all' || String(row.type_id) === type
  ))
  const totals = {}
  if (type === 'all') {
    for (const row of rows) {
      for (const { key } of mortalityColumns) {
        if (row[key] != null) totals[key] = (totals[key] ?? 0) + Number(row[key])
      }
    }
  }
  const tableRows = type === 'all' ? [{ type_id: 'all', cancer_name: 'All', ...totals }, ...rows] : rows

  return (
    <>
      <header>
        <h2 id="country-stats-heading">{countryRows[0]?.country_name ?? country.name}</h2>
        <p>Cancer rates per 100,000 people · All ages and both sexes</p>
      </header>

      <CountryMortalityTrend iso3={country.iso3} type={type} onTypeChange={setType} />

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
      {result?.rows && !rows.length && <p role="status">No rates are available for this selection in {year}.</p>}

      {rows.length > 0 && (
        <>
          <p className="country-stats-note">
            <strong>Mortality Rate</strong> = deaths per 100,000 people.{' '}
            <strong>Number</strong> = deaths in the selected year.{' '}
            <strong>Percent</strong> = share of all deaths in that country and year.
          </p>
          <table>
            <caption>
              Cancer mortality by type in {year}{type === 'all' && ' · All sums the available values for this year'}
            </caption>
            <thead>
              <tr>
                <th scope="col">Cancer type</th>
                {mortalityColumns.map(({ key, label }) => <th key={key} scope="col">{label}</th>)}
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row) => (
                <tr key={row.type_id}>
                  <th scope="row">{row.cancer_name}</th>
                  {mortalityColumns.map(({ key, format }) => (
                    <td key={key}>{row[key] == null ? 'No data' : format.format(row[key])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  )
}
