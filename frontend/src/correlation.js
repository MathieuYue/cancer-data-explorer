import { combinedMortalityRates } from './countryRates.js'

export function numericSeries(rows, valueKey) {
  return new Map(rows
    .filter((row) => row[valueKey] != null && Number.isFinite(Number(row[valueKey])))
    .map((row) => [Number(row.year), Number(row[valueKey])]))
}

export function pairedObservations(xSeries, ySeries) {
  return [...ySeries]
    .filter(([id]) => xSeries.has(id))
    .map(([id, y]) => ({ id, x: xSeries.get(id), y }))
}

export function pearson(points) {
  if (points.length < 3) return null

  const meanX = points.reduce((sum, { x }) => sum + x, 0) / points.length
  const meanY = points.reduce((sum, { y }) => sum + y, 0) / points.length
  let covariance = 0
  let varianceX = 0
  let varianceY = 0
  for (const { x, y } of points) {
    const dx = x - meanX
    const dy = y - meanY
    covariance += dx * dy
    varianceX += dx * dx
    varianceY += dy * dy
  }
  if (!varianceX || !varianceY) return null
  return Math.max(-1, Math.min(1, covariance / Math.sqrt(varianceX * varianceY)))
}

async function fetchRows(url, signal) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`Request failed (${response.status})`)
  return response.json()
}

export async function loadCorrelation(request, controller) {
  const { signal } = controller
  if (request.mode === 'countries') return loadCountryComparison(request, signal)

  const { country, type, measure, startYear, endYear, indicators } = request
  const period = { iso3: country, start_year: startYear, end_year: endYear }

  async function loadOutcome() {
    if (measure === 'Deaths') {
      const query = new URLSearchParams(period)
      if (type !== 'all') query.set('type_id', type)
      const rows = await fetchRows(`/cancer/burden/trend-metrics?${query}`, signal)
      return numericSeries(type === 'all' ? combinedMortalityRates(rows) : rows, 'death_rate')
    }

    // The existing incidence endpoint returns one year at a time.
    const rows = []
    for (let year = startYear; year <= endYear; year += 1) {
      const rates = await fetchRows(`/cancer/burden/country-rates?year=${year}`, signal)
      const matches = rates.filter((row) => row.iso3_code === country && row.measure === 'Incidence' &&
        (type === 'all' || String(row.type_id) === type))
      if (matches.length) {
        rows.push({ year, rate: matches.reduce((total, row) => total + Number(row.rate), 0) })
      }
    }
    return numericSeries(rows, 'rate')
  }

  const [outcome, ...series] = await Promise.all([
    loadOutcome(),
    ...indicators.map(async ([code, label]) => {
      const query = new URLSearchParams({ ...period, wb_code: code })
      const rows = await fetchRows(`/indicators/values?${query}`, signal)
      return { code, label, unit: rows.find((row) => row.unit)?.unit, values: numericSeries(rows, 'value') }
    }),
  ])
  return { outcome, series }
}

async function loadCountryComparison({ year, countryRates, indicators }, signal) {
  const outcome = new Map()
  for (const { iso3_code: id, rate } of countryRates) {
    outcome.set(id, (outcome.get(id) ?? 0) + Number(rate))
  }
  const names = new Map(countryRates.map(({ iso3_code: id, country_name: name }) => [id, name]))
  const series = indicators.map(([code, label]) => ({ code, label, values: new Map() }))
  const byCode = new Map(series.map((indicator) => [indicator.code.toUpperCase(), indicator]))
  const query = new URLSearchParams({ year })
  for (const code of byCode.keys()) query.append('wb_code', code)
  const rows = await fetchRows(`/indicators/values-by-year?${query}`, signal)

  for (const { iso3_code: id, wb_code: code, value, unit } of rows) {
    const indicator = byCode.get(code)
    if (!indicator || !outcome.has(id) || value == null || !Number.isFinite(Number(value))) continue
    indicator.values.set(id, Number(value))
    indicator.unit ||= unit
  }
  return { outcome, series, names }
}
