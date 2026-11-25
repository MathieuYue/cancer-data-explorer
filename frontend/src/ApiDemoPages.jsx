import { useState } from 'react'
import { formatRate, useCountryRates, years } from './countryRates.js'
import { useApiRows } from './useApiRows.js'
import './ApiDemoPages.css'

const latestYear = years[0]
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 })
const rate = (value) => formatRate.format(value)
const count = (value) => number.format(value)
const percent = (value) => `${number.format(value)}%`

const trendColumns = [
  ['year', 'Year'],
  ['death_rate', 'Deaths per 100,000', rate],
  ['change_pct', 'Change from prior year', percent],
  ['five_year_mean', 'Five-year average per 100,000', rate],
]

const regionalColumns = [
  ['region', 'Region'],
  ['region_rank', 'Rank'],
  ['country_name', 'Country'],
  ['total_death_rate', 'Combined deaths per 100,000', rate],
]

const trialColumns = [
  ['coverage_rank', 'Rank'],
  ['country_name', 'Country'],
  ['trial_count', 'Trials started', count],
  ['total_deaths', 'Deaths', count],
  ['trials_per_1000_deaths', 'Trials per 1,000 deaths', rate],
]

export function MortalityTrends() {
  const options = useCountryRates(latestYear)
  const rows = options?.rows ?? []
  const countries = new Map(rows
    .filter((row) => row.measure === 'Deaths')
    .map((row) => [row.iso3_code, row.country_name]))
  const [selectedCountry, setSelectedCountry] = useState('')
  const [selectedType, setSelectedType] = useState('')
  const country = selectedCountry || firstOption(countries)
  const types = cancerTypes(rows.filter((row) => row.iso3_code === country))
  const type = types.has(selectedType) ? selectedType : firstOption(types)
  const query = new URLSearchParams({ iso3: country, type_id: type, end_year: latestYear })
  const url = country && type ? `/cancer/burden/trend-metrics?${query}` : null

  return (
    <DemoPage title="Mortality trends" description="Annual mortality rates, year-over-year changes, and five-year averages for one country and cancer type.">
      <div className="api-demo-controls">
        <DemoSelect label="Country" choices={countries} value={country} onChange={setSelectedCountry} />
        <DemoSelect label="Cancer type" choices={types} value={type} onChange={setSelectedType} />
      </div>
      <DemoResults url={url} options={options} columns={trendColumns} rowKey={(row) => row.year} />
    </DemoPage>
  )
}

export function RegionalRankings() {
  return (
    <DemoPage title="Regional rankings" description="Countries in the top five ranks within each region in 2023, based on the sum of available cancer-specific mortality rates.">
      <DemoResults url="/cancer/burden/regional-mortality-rank" columns={regionalColumns} rowKey={(row) => `${row.region}/${row.country_name}`} />
    </DemoPage>
  )
}

export function TrialCoverage() {
  const options = useCountryRates(latestYear)
  const types = cancerTypes(options?.rows ?? [])
  const [selectedType, setSelectedType] = useState('')
  const type = selectedType || firstOption(types)
  const query = new URLSearchParams({ type_id: type, start_year: 2019, end_year: 2023 })
  const url = type ? `/cancer/trials/coverage?${query}` : null

  return (
    <DemoPage title="Clinical trial coverage" description="Trial starts per 1,000 deaths by country and cancer type, from 2019 through 2023. Includes countries with mortality data for all five years.">
      <div className="api-demo-controls">
        <DemoSelect label="Cancer type" choices={types} value={type} onChange={setSelectedType} />
      </div>
      <DemoResults url={url} options={options} columns={trialColumns} rowKey={(row) => row.iso3_code} />
    </DemoPage>
  )
}

function cancerTypes(rows) {
  return new Map(rows
    .filter((row) => row.measure === 'Deaths')
    .map((row) => [String(row.type_id), row.cancer_name]))
}

function sortedOptions(choices) {
  return [...choices].sort(([, left], [, right]) => left.localeCompare(right))
}

function firstOption(choices) {
  return sortedOptions(choices)[0]?.[0] ?? ''
}

function DemoSelect({ label, choices, value, onChange }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value)} disabled={!choices.size}>
        {!choices.size && <option value="">No options available</option>}
        {sortedOptions(choices).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
      </select>
    </label>
  )
}

function DemoPage({ title, description, children }) {
  return (
    <section className="api-demo" aria-labelledby="api-demo-title">
      <h1 id="api-demo-title">{title}</h1>
      <p>{description}</p>
      {children}
    </section>
  )
}

function DemoResults({ url, options, columns, rowKey }) {
  const result = useApiRows(url)

  if (!url) {
    if (options?.error) return <p role="alert">Could not load filter options. {options.error}</p>
    return <p role="status">{options ? 'No filter options are available.' : 'Loading filter options…'}</p>
  }

  return (
    <>
      <p className="api-demo-endpoint"><code>GET {url}</code></p>
      {!result && <p role="status">Loading results…</p>}
      {result?.error && <p role="alert">Could not load results. {result.error}</p>}
      {result?.rows?.length === 0 && <p role="status">No results for this request.</p>}
      {result?.rows?.length > 0 && (
        <div className="api-demo-table">
          <table aria-label="API results">
            <thead>
              <tr>{columns.map(([key, label]) => <th key={key} scope="col">{label}</th>)}</tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={rowKey(row)}>
                  {columns.map(([key, , format]) => (
                    <td key={key}>{row[key] == null ? '—' : format ? format(row[key]) : row[key]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
