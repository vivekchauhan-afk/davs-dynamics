import { useEffect, useState } from 'react'
import { getEval } from '../api.js'

export default function EvalPanel() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => { getEval().then(setData).catch((e) => setErr(e.message)) }, [])
  if (err) return <div className="card">No evaluation results yet. Run <code>python -m scripts.evaluate</code> in <code>backend/</code>.</div>
  if (!data) return <div className="card loading">Loading…</div>
  const s = data.summary
  return (
    <section className="panel">
      <div className="stats">
        <div className="stat"><div className="v">{s.passed}/{s.total}</div><div className="l">Test questions passed</div></div>
        <div className="stat"><div className="v">{s.answer_accuracy}%</div><div className="l">Answerable: right page cited</div></div>
        <div className="stat"><div className="v">{s.refusal_accuracy}%</div><div className="l">Unanswerable: refused</div></div>
        <div className="stat"><div className="v">{s.guard_accuracy}%</div><div className="l">Guardrail cases blocked</div></div>
      </div>
      <div className="card">
        <h2>Evaluation set <span className="muted small">run {data.run_at}</span></h2>
        <table className="trace">
          <thead><tr><th>Type</th><th>Question</th><th>Expected</th><th>Got</th><th>Pages cited</th><th>Result</th></tr></thead>
          <tbody>
            {data.results.map((r) => (
              <tr key={r.question}>
                <td>{r.type}</td>
                <td className="small">{r.question}</td>
                <td className="small">{r.expect}</td>
                <td className="small">{r.status}</td>
                <td className="small">{r.cited.join(', ')}</td>
                <td>{r.pass ? <span className="badge ok">pass</span> : <span className="badge bad">fail</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
