async function req(path, opts) {
  const r = await fetch(path, opts)
  if (!r.ok) {
    let detail = `${r.status}`
    try {
      const j = await r.json()
      detail = typeof j.detail === 'string' ? j.detail : 'Invalid question (3-500 characters).'
    } catch { /* non-JSON error */ }
    throw new Error(detail)
  }
  return r.json()
}

export const ask = (question) =>
  req('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })

export const getMetrics = () => req('/api/metrics')
export const getSources = () => req('/api/sources')
export const getEval = () => req('/api/eval')
