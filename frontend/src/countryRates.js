import { useApiRows } from './useApiRows.js'

export const years = Array.from({ length: 24 }, (_, index) => 2023 - index)
export const formatRate = new Intl.NumberFormat(undefined, { maximumSignificantDigits: 4 })

export function mapYear(params) {
  const year = Number(params.get('year'))
  return years.includes(year) ? year : years[0]
}

export function useCountryRates(year) {
  return useApiRows(`/cancer/burden/country-rates?year=${year}`)
}
