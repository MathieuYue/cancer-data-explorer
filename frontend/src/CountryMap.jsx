import { useState } from 'react'
import { formatRate, mapYear, useCountryRates } from './countryRates.js'
import countryPaths from './assets/countries.json'
import './CountryMap.css'

const colors = ['#c9f0e8', '#83d9c8', '#36b6a5', '#087f80', '#00585e']
const placeholderColors = ['#d9deed', '#e3d9ed', '#eadbe4', '#d7e2ec']
const measures = { Deaths: 'Mortality rate', Incidence: 'Incidence rate' }
// Natural Earth 5.1.2 Admin 0 Countries and Map Units, projected to the SVG view box.
const countries = [...countryPaths].sort((a, b) => a.name.localeCompare(b.name))
const mapCountries = [...countries].sort((a, b) => Number(Boolean(a.marker)) - Number(Boolean(b.marker)))

export default function CountryMap({ params }) {
  const year = mapYear(params)
  const measure = params.get('measure') === 'Incidence' ? 'Incidence' : 'Deaths'
  const typeId = params.get('type') ?? ''
  const [selection, setSelection] = useState('')
  const [hovered, setHovered] = useState('')
  const current = useCountryRates(year)
  const rows = current?.rows ?? []
  const types = new Map(rows.map((row) => [String(row.type_id), row.cancer_name]))
  const activeType = types.has(typeId) ? typeId : null
  const cancerLabel = activeType === null ? 'All cancer types' : types.get(activeType)
  const rates = new Map()
  for (const row of rows) {
    if (row.measure !== measure || (activeType !== null && String(row.type_id) !== activeType)) continue
    const previousRate = rates.get(row.iso3_code)?.rate ?? 0
    rates.set(row.iso3_code, { ...row, rate: previousRate + Number(row.rate) })
  }
  const mappedRates = countries
    .filter(({ iso3 }) => rates.has(iso3))
    .map(({ iso3 }) => Number(rates.get(iso3).rate))
  const interval = Math.max(1, Math.ceil(Math.max(0, ...mappedRates) / colors.length))
  const hoveredCountry = countries.find(({ id }) => id === hovered)
  const selectedCountry = countries.find(({ id }) => id === selection)
  const highlightedCountry = hoveredCountry ?? selectedCountry
  const unit = measure === 'Deaths' ? 'deaths' : 'new cases'

  function countryUrl(id) {
    const query = new URLSearchParams({ country: id, year, measure })
    if (types.has(typeId)) query.set('mapType', typeId)
    return `?${query}`
  }

  function countryColor(id, iso3) {
    const row = rates.get(iso3)
    if (!row) {
      const colorIndex = [...id].reduce((hash, character) => hash * 31 + character.charCodeAt(0), 0)
      return placeholderColors[colorIndex % placeholderColors.length]
    }
    return colors[Math.min(colors.length - 1, Math.floor(Number(row.rate) / interval))]
  }

  function countrySummary(country) {
    const rate = rates.get(country.iso3)
    return (
      <>
        <strong>{rate?.country_name ?? country.name}</strong>
        {' · '}
        {rate ? `${formatRate.format(rate.rate)} ${unit} per 100,000 people` :
          (current?.rows ? 'No data for this view' : 'Rate unavailable')}
      </>
    )
  }

  return (
    <div className="site-shell explorer-dashboard">
      <section className="country-map dashboard-map" id="global-map" aria-label="Global cancer map">
        <div className="map-viewport">
          <div className="map-plot">
            <svg viewBox="0 0 960 540" role="img" aria-label={`World map of ${measures[measure].toLowerCase()} for ${cancerLabel} in ${year}. Click a country or use the country menu to open its stats page.`}>
              {mapCountries.map(({ id, iso3, name, path, marker }) => (
                <a
                  key={id}
                  href={countryUrl(id)}
                  tabIndex={-1}
                  aria-label={`View stats for ${name}`}
                  onPointerEnter={(event) => {
                    if (event.pointerType !== 'touch') setHovered(id)
                  }}
                  onPointerLeave={() => setHovered('')}
                  onDragStart={(event) => event.preventDefault()}
                >
                  <path d={path} fill={countryColor(id, iso3)} className="map-country" />
                  {marker && <path d={marker} fill={countryColor(id, iso3)} className="map-country" />}
                </a>
              ))}
              {highlightedCountry && <path d={highlightedCountry.marker ?? highlightedCountry.path} className="map-country-outline" />}
            </svg>
            {hoveredCountry && <p className="map-preview" aria-hidden="true">{countrySummary(hoveredCountry)}</p>}
          </div>
          <div className="map-legend" aria-label={`Legend for ${unit} per 100,000 people`}>
            <span className="map-legend-context">{cancerLabel} · {year}</span>
            <strong>{measure === 'Deaths' ? 'Deaths' : 'New cases'} per 100,000</strong>
            {mappedRates.length > 0 && colors.map((color, index) => (
              <span key={color}>
                <i style={{ background: color }} />
                {index * interval}{index < colors.length - 1 ? `–<${(index + 1) * interval}` : '+'}
              </span>
            ))}
          </div>
        </div>

        <div className="map-details map-keyboard-picker" id="country-selector">
          <label>
            Country or territory
            <select value={selection} onChange={(event) => {
              setSelection(event.target.value)
              setHovered('')
            }}>
              <option value="">Select a country</option>
              {countries.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
            </select>
          </label>
          {selection && <a className="country-stats-link" href={countryUrl(selection)}>View country stats</a>}
          {selectedCountry && <p>{countrySummary(selectedCountry)}</p>}
        </div>

        {(!current || current.error || !mappedRates.length) && (
          <p className="map-status" role="status">
            {!current ? 'Loading cancer rates…' : current.error
              ? `Could not load cancer rates. ${current.error}`
              : `No ${measures[measure].toLowerCase()} data available for this view.`}
          </p>
        )}
      </section>
    </div>
  )
}
