import { useEffect, useState } from 'react'
import { getSources } from '../api.js'

export default function SourcesPanel() {
  const [rows, setRows] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => { getSources().then(setRows).catch((e) => setErr(e.message)) }, [])
  if (err) return <div className="error">{err}</div>
  if (!rows) return <div className="card loading">Loading…</div>
  return (
    <section className="panel">
      <div className="card">
        <h2>Source register</h2>
        <p className="muted small">The assistant answers only from these documents. No news, broker notes or websites are used.</p>
        <table className="trace">
          <thead><tr><th>Company</th><th>Title</th><th>Fiscal year</th><th>Pages</th><th>Source</th><th>Credibility</th><th>Downloaded</th><th>File</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.company}>
                <td>{r.company}</td>
                <td><a href={r.url} target="_blank" rel="noreferrer">{r.title}</a></td>
                <td>{r.fiscal_year}</td>
                <td className="num">{r.pages}</td>
                <td>{r.source}</td>
                <td>{r.credibility}</td>
                <td>{r.downloaded}</td>
                <td><a href={`/pdf/${r.file}`} target="_blank" rel="noreferrer">{r.file}</a></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
