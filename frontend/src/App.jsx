import { useState } from 'react'
import AskPanel from './components/AskPanel.jsx'
import ComparePanel from './components/ComparePanel.jsx'
import SourcesPanel from './components/SourcesPanel.jsx'
import EvalPanel from './components/EvalPanel.jsx'

const TABS = [
  { id: 'ask', label: 'Ask the reports' },
  { id: 'compare', label: 'Compare' },
  { id: 'sources', label: 'Sources' },
  { id: 'eval', label: 'Evaluation' },
]

export default function App() {
  const [tab, setTab] = useState('ask')
  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Annual Report Analyst</h1>
          <p className="sub">TCS · Infosys · HCLTech — FY2025-26 annual reports. Every answer is cited to a page; anything else is refused.</p>
        </div>
        <nav className="tabs" role="tablist">
          {TABS.map((t) => (
            <button key={t.id} role="tab" aria-selected={tab === t.id}
              className={tab === t.id ? 'tab active' : 'tab'} onClick={() => setTab(t.id)}>
              {t.label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {tab === 'ask' && <AskPanel />}
        {tab === 'compare' && <ComparePanel />}
        {tab === 'sources' && <SourcesPanel />}
        {tab === 'eval' && <EvalPanel />}
      </main>
      <footer className="footer">Answers come only from the annual reports listed under Sources. Not investment advice.</footer>
    </div>
  )
}
