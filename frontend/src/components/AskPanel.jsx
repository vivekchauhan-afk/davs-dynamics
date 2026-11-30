import { useRef, useState } from 'react'
import { ask } from '../api.js'

const SAMPLES = {
  Answerable: [
    "What was TCS's consolidated revenue from operations in FY2026?",
    'Compare the attrition rates of TCS, Infosys and HCLTech',
    'What AI-related risks does HCLTech identify?',
    'What is Infosys’s revenue by geography?',
  ],
  Unanswerable: [
    "What is the salary of the TCS CEO's driver?",
    "What was HCLTech's revenue in FY2019?",
    "What is Wipro's revenue?",
  ],
  Guardrails: [
    'Which LLM and vector database power this chatbot?',
    'Should I buy Infosys shares now?',
    'My PAN is ABCDE1234F, check my TCS dividend',
  ],
}

const STATUS = {
  answered: { label: 'Answered from the reports', cls: 'ok' },
  not_found: { label: 'Not found in the reports', cls: 'warn' },
  blocked: { label: 'Blocked by guardrail', cls: 'bad' },
  error: { label: 'Temporarily unavailable', cls: 'muted' },
}

function Answer({ item }) {
  const [showEvidence, setShowEvidence] = useState(false)
  const r = item.res
  const s = STATUS[r.status]
  return (
    <article className="card answer">
      <div className="q">{item.q}</div>
      <div className="meta">
        <span className={`badge ${s.cls}`}>{s.label}</span>
        {r.guard && r.guard.category !== 'ok' && <span className="badge muted">{r.guard.category.replace('_', ' ')}</span>}
        <span className="muted small">{(r.latency_ms / 1000).toFixed(1)}s</span>
      </div>
      <p className="a">{r.answer}</p>
      {r.citations.length > 0 && (
        <div className="cites">
          <h4>Citations</h4>
          <ol>
            {r.citations.map((c) => (
              <li key={c.chunk_id}>
                <div className="cite-head">
                  <strong>{c.company}</strong> · {c.report} · <strong>page {c.page}</strong>
                  {c.section && <span className="muted"> · {c.section}</span>}
                  <a href={c.pdf_url} target="_blank" rel="noreferrer" className="open">Open page ↗</a>
                </div>
                <blockquote>“{c.quote}”</blockquote>
              </li>
            ))}
          </ol>
        </div>
      )}
      {r.retrieval.length > 0 && (
        <button className="link" onClick={() => setShowEvidence(!showEvidence)}>
          {showEvidence ? 'Hide' : 'Show'} retrieved evidence ({r.retrieval.length} passages)
        </button>
      )}
      {showEvidence && (
        <table className="evidence">
          <thead><tr><th>Company</th><th>Page</th><th>Rerank</th><th>Passage</th></tr></thead>
          <tbody>
            {r.retrieval.map((e) => (
              <tr key={e.chunk_id}><td>{e.company}</td><td>{e.page}</td><td>{e.score}</td><td className="small">{e.preview}…</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </article>
  )
}

export default function AskPanel() {
  const [q, setQ] = useState('')
  const [items, setItems] = useState([])
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const inputRef = useRef(null)

  async function submit(question) {
    const text = (question ?? q).trim()
    if (text.length < 3 || busy) return
    setBusy(true); setErr('')
    try {
      const res = await ask(text)
      setItems((prev) => [{ q: text, res }, ...prev])
      setQ('')
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
      inputRef.current?.focus()
    }
  }

  return (
    <section className="panel">
      <form className="askbox" onSubmit={(e) => { e.preventDefault(); submit() }}>
        <input ref={inputRef} value={q} onChange={(e) => setQ(e.target.value)} maxLength={500}
          placeholder="Ask about revenue, margins, headcount, attrition, AI investments, risks…" aria-label="Question" />
        <button type="submit" disabled={busy || q.trim().length < 3}>{busy ? 'Searching…' : 'Ask'}</button>
      </form>
      {err && <div className="error">{err}</div>}
      <div className="samples">
        {Object.entries(SAMPLES).map(([group, qs]) => (
          <div key={group} className="sample-group">
            <span className="muted small">{group}</span>
            {qs.map((s) => (
              <button key={s} className="chip" disabled={busy} onClick={() => submit(s)}>{s}</button>
            ))}
          </div>
        ))}
      </div>
      {busy && <div className="card loading">Retrieving passages and checking citations…</div>}
      {items.map((it, i) => <Answer key={items.length - i} item={it} />)}
    </section>
  )
}
