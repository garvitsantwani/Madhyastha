import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

const roles = [
  ['buyer', 'Buyer'],
  ['seller', 'Seller'],
  ['arbiter', 'Arbiter'],
]

async function post(url, options, download = false) {
  let response
  try {
    response = await fetch(url, { method: 'POST', ...options })
  } catch {
    throw new Error('Could not reach the backend. Check that FastAPI is running.')
  }
  if (download && response.ok) return response.blob()
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const detail = Array.isArray(data?.detail) ? data.detail[0]?.msg : data?.detail
    throw new Error(detail || 'The request failed. Check that FastAPI is running.')
  }
  return data
}

function splitTerms(value) {
  return value.split('\n').map((term) => term.trim()).filter(Boolean)
}

function DraftReview({ file, passage, recommendation, disabled }) {
  const [decision, setDecision] = useState('')
  const [edited, setEdited] = useState(recommendation.proposed_clause)
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState('')
  const [downloaded, setDownloaded] = useState(false)
  const isPdf = file.name.toLowerCase().endsWith('.pdf')

  async function download(event) {
    event.preventDefault()
    if (!decision) return
    const body = new FormData()
    body.append('file', file)
    body.append('passage_number', passage.number)
    body.append('original_text', passage.text)
    body.append('decision', decision)
    const kind = event.nativeEvent.submitter?.value || 'clean'
    body.append('draft_kind', kind)
    if (decision !== 'keep') {
      body.append('approved_text', decision === 'edit' ? edited : recommendation.proposed_clause)
    }

    setError('')
    setDownloaded(false)
    setDownloading(true)
    try {
      const blob = await post('/documents/draft', { body }, true)
      const url = URL.createObjectURL(blob)
      const link = window.document.createElement('a')
      link.href = url
      link.download = kind === 'redline' ? 'madhyastha-redline.docx' : 'madhyastha-draft.docx'
      window.document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
      setDownloaded(true)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setDownloading(false)
    }
  }

  return (
    <section className="panel mt-6" aria-labelledby="draft-title">
      <h2 id="draft-title">Review and download</h2>
      <form onSubmit={download}>
        <fieldset className="mt-4 grid gap-4" disabled={disabled || downloading}>
          <label>Wording to include
            <select required value={decision} onChange={(event) => {
              setDecision(event.target.value)
              setDownloaded(false)
              setError('')
            }}>
              <option value="">Choose what to use</option>
              <option value="accept">Use the Arbiter recommendation</option>
              <option value="edit">Edit the recommendation</option>
              <option value="keep">Keep the original wording</option>
            </select>
          </label>
          {decision === 'edit' && (
            <label>Reviewed wording
              <textarea required rows="5" value={edited} onChange={(event) => setEdited(event.target.value)} />
            </label>
          )}
          {decision === 'accept' && <blockquote className="whitespace-pre-wrap">{recommendation.proposed_clause}</blockquote>}
          {decision === 'keep' && <blockquote className="whitespace-pre-wrap">{passage.text}</blockquote>}
          {isPdf && <p className="text-sm text-stone-600">The Word draft is rebuilt from extracted PDF text. Review the formatting and any text that did not extract.</p>}
          <div className="flex flex-wrap gap-3">
            <button type="submit" value="clean" disabled={!decision || (decision === 'edit' && !edited.trim())}>
              {downloading ? 'Preparing download…' : 'Download Word draft'}
            </button>
            <button type="submit" value="redline" disabled={!decision || (decision === 'edit' && !edited.trim())}>
              Download redline
            </button>
          </div>
        </fieldset>
      </form>
      {downloaded && <p role="status" className="mt-3 text-sm text-emerald-800">Download started.</p>}
      {error && <p role="alert" className="mt-3 text-sm text-red-800">{error}</p>}
    </section>
  )
}

function App() {
  const [file, setFile] = useState(null)
  const [document, setDocument] = useState(null)
  const [selected, setSelected] = useState('')
  const [results, setResults] = useState(null)
  const [pending, setPending] = useState('')
  const [error, setError] = useState('')
  const passage = document?.passages.find((item) => String(item.number) === selected)

  async function upload(event) {
    event.preventDefault()
    if (!file) return
    setDocument(null)
    setSelected('')
    setResults(null)
    setError('')
    setPending('upload')
    const body = new FormData()
    body.append('file', file)
    try {
      setDocument(await post('/documents/extract', { body }))
    } catch (failure) {
      setError(failure.message)
    } finally {
      setPending('')
    }
  }

  async function negotiate(event) {
    event.preventDefault()
    if (!passage) return
    const form = new FormData(event.currentTarget)
    setResults(null)
    setError('')
    setPending('negotiation')
    try {
      setResults(await post('/negotiations/run', {
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          original_clause: passage.text,
          category: form.get('category'),
          context: form.get('context').trim() || null,
          buyer_preferences: splitTerms(form.get('buyer')),
          seller_preferences: splitTerms(form.get('seller')),
        }),
      }))
    } catch (failure) {
      setError(failure.message)
    } finally {
      setPending('')
    }
  }

  return (
    <main className="mx-auto max-w-6xl px-5 py-10 sm:px-9 sm:py-14">
      <header className="mb-10 border-b border-stone-300 pb-7">
        <h1 className="text-5xl sm:text-6xl">Madhyastha</h1>
        <p className="mt-2 text-stone-600">Contract negotiation workspace</p>
      </header>

      <div className="grid items-start gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <section className="panel">
          <h2>Contract</h2>
          <form onSubmit={upload}>
            <label htmlFor="contract" className="mt-4">Word or PDF file</label>
            <input id="contract" type="file" accept=".docx,.pdf" required
              disabled={Boolean(pending)} onChange={(event) => {
                setFile(event.target.files[0] ?? null)
                setDocument(null)
                setResults(null)
                setSelected('')
                setError('')
              }} />
            <button disabled={!file || Boolean(pending)} className="mt-4" type="submit">
              {pending === 'upload' ? 'Extracting…' : 'Extract passages'}
            </button>
          </form>
          {document && (
            <div className="mt-6 border-t border-stone-200 pt-4">
              <p className="mb-3 break-all text-sm text-stone-600">{document.filename}</p>
              <label htmlFor="passage">Passage to review</label>
              <select id="passage" value={selected} disabled={Boolean(pending)}
                onChange={(event) => {
                  setSelected(event.target.value)
                  setResults(null)
                  setError('')
                }}>
                <option value="">Choose a passage</option>
                {document.passages.map((item) => (
                  <option key={item.number} value={item.number}>
                    {item.number}{item.page_number ? ` · Page ${item.page_number}` : ''} · {item.text.replace(/\s+/g, ' ').slice(0, 80)}
                  </option>
                ))}
              </select>
              {passage && <blockquote className="mt-4 max-h-64 overflow-auto whitespace-pre-wrap">{passage.text}</blockquote>}
            </div>
          )}
        </section>

        <section className="panel">
          <h2>Negotiation</h2>
          {!passage ? <p className="mt-3 text-stone-600">Choose a contract passage to begin.</p> : (
            <form key={selected} onSubmit={negotiate}>
              <fieldset disabled={Boolean(pending)} className="mt-4 grid gap-4">
                <label>Clause category
                  <input name="category" placeholder="For example, payment" required />
                </label>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label>Buyer preferences
                    <textarea name="buyer" rows="3" placeholder="One preference per line" />
                  </label>
                  <label>Seller preferences
                    <textarea name="seller" rows="3" placeholder="One preference per line" />
                  </label>
                </div>
                <label>Context <span className="font-normal text-stone-500">(optional)</span>
                  <textarea name="context" rows="2" />
                </label>
                <p className="text-sm text-stone-600">The selected passage and these details will be sent to the model provider.</p>
                <button type="submit" className="justify-self-start">
                  {pending === 'negotiation' ? 'Running negotiation…' : 'Run negotiation'}
                </button>
              </fieldset>
            </form>
          )}
        </section>
      </div>

      {pending && <p role="status" className="mt-4 text-sm text-stone-600">
        {pending === 'upload' ? 'Reading the contract.' : 'Waiting for the Buyer, Seller, and Arbiter.'}
      </p>}
      {error && <p role="alert" className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-red-900">{error}</p>}
      {results && (
        <section className="mt-8" aria-labelledby="recommendations">
          <h2 id="recommendations" className="mb-4">Recommendations for human review</h2>
          <div className="grid gap-5 lg:grid-cols-3">
            {roles.map(([role, name]) => {
              const result = results[role]
              return (
                <article key={role} className="panel">
                  <div className="flex items-center justify-between gap-2">
                    <h3>{name}</h3>
                    <span className="decision">{result.decision}</span>
                  </div>
                  <blockquote className="mt-4 whitespace-pre-wrap">{result.proposed_clause}</blockquote>
                  <p className="mt-4 text-sm leading-relaxed">{result.reason}</p>
                  {result.identified_risks.length > 0 && (
                    <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-stone-600">
                      {result.identified_risks.map((risk, index) => <li key={index}>{risk}</li>)}
                    </ul>
                  )}
                </article>
              )
            })}
          </div>
        </section>
      )}
      {results && passage && file && (
        <DraftReview file={file} passage={passage} recommendation={results.arbiter} disabled={Boolean(pending)} />
      )}
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
