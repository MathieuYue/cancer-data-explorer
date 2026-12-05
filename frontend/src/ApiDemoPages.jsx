import { useState } from 'react'
import { combinedMortalityRates, firstYear, formatRate, useCountryRates, years } from './countryRates.js'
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
  const [selectedType, setSelectedType] = useState('all')
  const country = selectedCountry || firstOption(countries)
  const types = cancerTypes(rows.filter((row) => row.iso3_code === country))
  const type = selectedType === 'all' || types.has(selectedType) ? selectedType : firstOption(types)
  const isAll = type === 'all'
  const query = new URLSearchParams({ iso3: country, start_year: firstYear, end_year: latestYear })
  if (!isAll) query.set('type_id', type)
  const url = country && types.size ? `/cancer/burden/trend-metrics?${query}` : null

  return (
    <DemoPage title="Mortality trends" description="Annual mortality rates, year-over-year changes, and five-year averages for the selected country and cancer types.">
      <div className="api-demo-controls">
        <DemoSelect label="Country" choices={countries} value={country} onChange={setSelectedCountry} />
        <DemoSelect label="Cancer type" choices={types} value={type} onChange={setSelectedType} includeAll />
      </div>
      {isAll && <p>All combines the available cancer types and shows years with complete coverage for those types.</p>}
      <DemoResults url={url} options={options} columns={trendColumns} rowKey={(row) => row.year}
        transformRows={isAll ? combinedTrendMetrics : undefined} />
    </DemoPage>
  )
}

function combinedTrendMetrics(rows) {
  const combined = combinedMortalityRates(rows)
  const rateByYear = new Map(combined.map(({ year, death_rate }) => [year, death_rate]))
  return combined.map(({ year, death_rate }) => {
    const previousRate = rateByYear.get(year - 1)
    const windowRates = Array.from({ length: 5 }, (_, offset) => rateByYear.get(year - offset))
    return {
      year,
      death_rate,
      change_pct: previousRate > 0 ? 100 * (death_rate - previousRate) / previousRate : null,
      five_year_mean: windowRates.every((value) => value !== undefined)
        ? windowRates.reduce((sum, value) => sum + value, 0) / windowRates.length : null,
    }
  })
}

export function RegionalRankings() {
  const [year, setYear] = useState(latestYear)
  return (
    <DemoPage title="Regional rankings" description={`Countries in the top five ranks within each region in ${year}, based on the sum of available cancer-specific mortality rates.`}>
      <div className="api-demo-controls">
        <YearSelect year={year} onChange={setYear} />
      </div>
      <DemoResults url={`/cancer/burden/regional-mortality-rank?year=${year}`} columns={regionalColumns} rowKey={(row) => `${row.region}/${row.country_name}`} />
    </DemoPage>
  )
}

export function TrialCoverage() {
  const options = useCountryRates(latestYear)
  const types = cancerTypes(options?.rows ?? [])
  const [year, setYear] = useState(latestYear)
  const [type, setType] = useState('all')
  const query = new URLSearchParams({ start_year: year, end_year: year })
  if (type !== 'all') query.set('type_id', type)

  return (
    <DemoPage title="Clinical trial coverage" description={`Trial starts per 1,000 deaths by country in ${year}. All combines cancer types with mortality data, counts each trial once per country, and includes countries with data for every included type.`}>
      <div className="api-demo-controls">
        <YearSelect year={year} onChange={setYear} />
        <DemoSelect label="Cancer type" choices={types} value={type} onChange={setType} includeAll />
      </div>
      <DemoResults url={`/cancer/trials/coverage?${query}`} columns={trialColumns} rowKey={(row) => row.iso3_code} />
    </DemoPage>
  )
}

function YearSelect({ year, onChange }) {
  return (
    <label>
      Year
      <select value={year} onChange={(event) => onChange(Number(event.target.value))}>
        {years.map((value) => <option key={value} value={value}>{value}</option>)}
      </select>
    </label>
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

function DemoSelect({ label, choices, value, onChange, includeAll = false }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value)} disabled={!choices.size}>
        {!choices.size && !includeAll && <option value="">No options available</option>}
        {includeAll && <option value="all">All</option>}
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

function DemoResults({ url, options, columns, rowKey, transformRows }) {
  const result = useApiRows(url)
  const rows = result?.rows && (transformRows ? transformRows(result.rows) : result.rows)

  if (!url) {
    if (options?.error) return <p role="alert">Could not load filter options. {options.error}</p>
    return <p role="status">{options ? 'No filter options are available.' : 'Loading filter options…'}</p>
  }

  return (
    <>
      <p className="api-demo-endpoint"><code>GET {url}</code></p>
      {!result && <p role="status">Loading results…</p>}
      {result?.error && <p role="alert">Could not load results. {result.error}</p>}
      {rows?.length === 0 && <p role="status">No results for this request.</p>}
      {rows?.length > 0 && (
        <div className="api-demo-table">
          <table aria-label="API results">
            <thead>
              <tr>{columns.map(([key, label]) => <th key={key} scope="col">{label}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((row) => (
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
