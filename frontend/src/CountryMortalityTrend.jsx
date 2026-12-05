import { combinedMortalityRates, firstYear, formatRate, years } from './countryRates.js'
import { useApiRows } from './useApiRows.js'
import './CountryMortalityTrend.css'

const width = 720
const height = 260
const plot = { left: 58, right: width - 24, top: 14, bottom: height - 34 }

export default function CountryMortalityTrend({ iso3, type, onTypeChange }) {
  const latestYear = years[0]
  const query = new URLSearchParams({ iso3, start_year: firstYear, end_year: latestYear })
  const result = useApiRows(iso3 ? `/cancer/burden/trend-metrics?${query}` : null)
  const rows = result?.rows ?? []
  const types = new Map(rows.map((row) => [String(row.type_id), row.cancer_name]))
  const isAll = type === 'all'
  const cancerName = isAll ? 'All available cancer types' : types.get(type)
  const series = (isAll
    ? combinedMortalityRates(rows)
    : rows.filter((row) => String(row.type_id) === type)
  ).sort((a, b) => a.year - b.year)

  return (
    <section className="country-trend" aria-labelledby="country-trend-heading">
      <h3 id="country-trend-heading">Mortality trend</h3>
      <p>Deaths per 100,000 people · All ages and both sexes</p>
      {iso3 && !result && <p role="status">Loading mortality trend…</p>}
      {result?.error && <p role="alert">Could not load mortality trend. {result.error}</p>}
      {(!iso3 || result?.rows?.length === 0) && <p>No mortality trend data are available.</p>}

      {types.size > 0 && (
        <label>
          Cancer type
          <select value={type} onChange={(event) => onTypeChange(event.target.value)}>
            <option value="all">All</option>
            {[...types].map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </select>
        </label>
      )}
      {isAll && types.size > 0 && <p>Combined rate for all available cancer types. Only years with complete data for those types are shown.</p>}
      {types.size > 0 && series.length === 0 && <p>No mortality trend data are available for this selection.</p>}
      {series.length > 0 && (
        <>
          <TrendChart rows={series} cancerName={cancerName} />
          <details>
            <summary>View annual values</summary>
            <table>
              <caption>{cancerName} mortality rates</caption>
              <thead><tr><th scope="col">Year</th><th scope="col">Deaths per 100,000</th></tr></thead>
              <tbody>
                {series.map(({ year, death_rate: deathRate }) => (
                  <tr key={year}><th scope="row">{year}</th><td>{formatRate.format(deathRate)}</td></tr>
                ))}
              </tbody>
            </table>
          </details>
        </>
      )}
    </section>
  )
}

function TrendChart({ rows, cancerName }) {
  const firstYear = rows[0].year
  const lastYear = rows.at(-1).year
  const yearSpan = lastYear - firstYear
  const maxRate = Math.max(...rows.map((row) => Number(row.death_rate)))
  const tickStep = maxRate > 0 ? Number((maxRate / 4).toPrecision(1)) : 1
  const maxTick = Math.ceil(maxRate / tickStep) || 4
  const x = (year) => yearSpan
    ? plot.left + (year - firstYear) / yearSpan * (plot.right - plot.left)
    : (plot.left + plot.right) / 2
  const y = (rate) => plot.bottom - Number(rate) / (maxTick * tickStep) * (plot.bottom - plot.top)
  const yearTicks = [firstYear]
  for (let year = Math.ceil((firstYear + 2) / 5) * 5; year <= lastYear - 2; year += 5) {
    yearTicks.push(year)
  }
  if (yearSpan) yearTicks.push(lastYear)

  const line = rows.map(({ year, death_rate: rate }, index) => (
    `${rows[index - 1]?.year === year - 1 ? 'L' : 'M'}${x(year)},${y(rate)}`
  )).join(' ')

  return (
    <svg className="mortality-trend-chart" viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={`${cancerName} mortality rate from ${firstYear} to ${lastYear}, in deaths per 100,000 people`}>
      {Array.from({ length: maxTick + 1 }, (_, index) => {
        const value = index * tickStep
        return (
          <g key={index}>
            <line x1={plot.left} x2={plot.right} y1={y(value)} y2={y(value)} />
            <text x={plot.left - 9} y={y(value)} textAnchor="end" dominantBaseline="middle">{formatRate.format(value)}</text>
          </g>
        )
      })}
      {yearTicks.map((year) => (
        <text key={year} x={x(year)} y={plot.bottom + 23} textAnchor="middle">{year}</text>
      ))}
      <path d={line} />
      {rows.map(({ year, death_rate: rate }) => (
        <circle key={year} cx={x(year)} cy={y(rate)} r="3.5">
          <title>{year}: {formatRate.format(rate)} deaths per 100,000</title>
        </circle>
      ))}
    </svg>
  )
}
