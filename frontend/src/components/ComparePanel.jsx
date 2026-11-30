import { useEffect, useMemo, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { getMetrics } from '../api.js'

const COLORS = { TCS: '#2563eb', Infosys: '#0d9488', HCLTech: '#c2410c' }
const REGION_COLORS = ['#2563eb', '#0d9488', '#ca8a04', '#9333ea']

const fmt = (v, unit) =>
  unit === '%' ? `${v.toFixed(1)}%` : unit === '₹ crore' ? `₹${v.toLocaleString('en-IN')} cr` : v.toLocaleString('en-IN')

function BarTip({ active, payload, unit }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="tip">
      <strong>{d.company}: {fmt(d.value, unit)}</strong>
      <div className="small">{d.basis}</div>
      <div className="small">Source: page {d.page}</div>
      <div className="small quote">“{d.quote}”</div>
    </div>
  )
}

function GeoTip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="tip">
      <strong>{label}</strong>
      {payload.map((p) => <div key={p.dataKey} className="small">{p.dataKey}: {p.value}%</div>)}
    </div>
  )
}

export default function ComparePanel() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  const [sel, setSel] = useState('revenue')

  useEffect(() => { getMetrics().then(setData).catch((e) => setErr(e.message)) }, [])
  const metric = useMemo(() => data?.metrics.find((m) => m.id === sel), [data, sel])

  if (err) return <div className="error">Could not load metrics: {err}</div>
  if (!data) return <div className="card loading">Loading metrics…</div>

  const isGeo = metric.chart === 'stacked'
  const regions = isGeo ? Object.keys(metric.values[0].shares) : []
  const geoRows = isGeo
    ? metric.values.map((v) => ({ name: `${v.company} (p.${v.page})`, ...v.shares }))
    : []

  return (
    <section className="panel">
      <div className="metric-tabs">
        {data.metrics.map((m) => (
          <button key={m.id} className={m.id === sel ? 'chip active' : 'chip'} onClick={() => setSel(m.id)}>{m.label}</button>
        ))}
      </div>

      <div className="card">
        <h2>{metric.label} <span className="muted">({metric.unit}, {data.fiscal_year.split(' (')[0]})</span></h2>
        <p className="muted small">{data.accounting_basis}. {data.page_convention}</p>
        <div className={metric.comparability.startsWith('Like-for-like') ? 'note ok' : 'note warn'}>
          <strong>{metric.comparability.startsWith('Like-for-like') ? 'Comparable: ' : 'Comparability note: '}</strong>
          {metric.comparability}
        </div>

        <div className="chart">
          <ResponsiveContainer width="100%" height={340}>
            {isGeo ? (
              <BarChart data={geoRows} layout="vertical" margin={{ left: 30, right: 30 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" domain={[0, 100]} unit="%" />
                <YAxis type="category" dataKey="name" width={130} />
                <Tooltip content={<GeoTip />} />
                <Legend />
                {regions.map((r, i) => (
                  <Bar key={r} dataKey={r} stackId="g" fill={REGION_COLORS[i]}>
                    <LabelList dataKey={r} position="center" fill="#fff" fontSize={11} formatter={(v) => (v >= 5 ? `${v}%` : '')} />
                  </Bar>
                ))}
              </BarChart>
            ) : (
              <BarChart data={metric.values} margin={{ top: 30, right: 20, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="company" />
                <YAxis tickFormatter={(v) => (metric.unit === '%' ? `${v}%` : v.toLocaleString('en-IN'))} width={90} />
                <Tooltip content={<BarTip unit={metric.unit} />} cursor={{ fillOpacity: 0.1 }} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={90}>
                  {metric.values.map((v) => <Cell key={v.company} fill={COLORS[v.company]} />)}
                  <LabelList dataKey="value" position="top" formatter={(v) => fmt(v, metric.unit)} />
                  <LabelList dataKey="page" position="insideBottom" fill="#fff" fontSize={12} formatter={(p) => `p.${p}`} />
                </Bar>
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>

        <h3>Values and where they come from</h3>
        <table className="trace">
          <thead>
            <tr><th>Company</th><th>Value</th><th>Basis</th><th>Page</th><th>Quote from the report</th><th>Check</th></tr>
          </thead>
          <tbody>
            {metric.values.map((v) => (
              <tr key={v.company}>
                <td><span className="dot" style={{ background: COLORS[v.company] }} />{v.company}</td>
                <td className="num">
                  {isGeo
                    ? Object.entries(v.shares).map(([r, s]) => <div key={r} className="small">{r.split(' /')[0]}: {s}%</div>)
                    : fmt(v.value, metric.unit)}
                  {v.prev && <div className="small muted">FY25: {fmt(v.prev, metric.unit)} ({(((v.value - v.prev) / v.prev) * 100).toFixed(1)}% YoY)</div>}
                </td>
                <td className="small">{v.basis}</td>
                <td><a href={v.pdf_url} target="_blank" rel="noreferrer">p.{v.page} ↗</a></td>
                <td className="small quote">“{v.quote}”</td>
                <td>{v.verified
                  ? <span className="badge ok" title="Value found verbatim on the cited PDF page">verified</span>
                  : <span className="badge bad">unverified</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {metric.values.some((v) => v.prev) && (
          <p className="muted small">YoY change is calculated by this app from the two values printed in the same cited table.</p>
        )}
      </div>
    </section>
  )
}
