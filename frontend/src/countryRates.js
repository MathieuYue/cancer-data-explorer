import { useApiRows } from './useApiRows.js'

export const firstYear = 2001
const latestYear = 2023
export const years = Array.from({ length: latestYear - firstYear + 1 }, (_, index) => latestYear - index)
export const formatRate = new Intl.NumberFormat(undefined, { maximumSignificantDigits: 4 })

export function combinedMortalityRates(rows) {
  const typeCount = new Set(rows.map((row) => row.type_id)).size
  const byYear = new Map()
  for (const { year, death_rate: rate } of rows) {
    const entry = byYear.get(year) ?? { year, death_rate: 0, observations: 0 }
    entry.death_rate += Number(rate)
    entry.observations += 1
    byYear.set(year, entry)
  }
  return [...byYear.values()]
    .filter(({ observations }) => observations === typeCount)
    .sort((a, b) => a.year - b.year)
}

export function mapYear(params) {
  const year = Number(params.get('year'))
  return years.includes(year) ? year : years[0]
}

export function useCountryRates(year) {
  return useApiRows(`/cancer/burden/country-rates?year=${year}`)
}
