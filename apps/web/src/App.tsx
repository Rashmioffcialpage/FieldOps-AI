import { useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'
import ReportHistory from './ReportHistory'
import SuggestMappingButton from './SuggestMappingButton'
import MappingFields, { initialMapping } from './MappingFields'

export type ValidationResult = {
  accepted_count: number
  rejected_count: number
  accepted: {
    row: number
    shipment: {
      shipment_id: string
      destination: string
      status: string
      expected_delivery: string
    }
  }[]
  rejected: { row: number; errors: string[] }[]
  persisted: boolean
}

export default function App() {
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<ValidationResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reportLabel, setReportLabel] = useState('Current file validation')
  const [customMapping, setCustomMapping] = useState(false)
  const [mapping, setMapping] = useState(initialMapping)

  async function validate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file || busy) return

    setError('')
    setResult(null)

    if (file.size > 1_000_000) {
      setError('Choose a CSV file no larger than 1 MB.')
      return
    }

    setBusy(true)
    try {
      const body = new FormData()
      body.append('file', file)
      if (customMapping) {
        body.append('mapping', JSON.stringify(mapping))
      }

      const endpoint = customMapping
        ? '/api/imports/validate-mapped'
        : '/api/imports/validate'
      const response = await fetch(endpoint, {
        method: 'POST',
        body,
        signal: AbortSignal.timeout(20_000),
      })

      if (!response.ok) {
        const problem = await response.json().catch(() => null)
        throw new Error(
          typeof problem?.detail === 'string'
            ? problem.detail
            : `Validation failed (HTTP ${response.status}).`,
        )
      }

      setResult(await response.json())
      setReportLabel('Current file validation')
    } catch (error) {
      setError(
        error instanceof Error ? error.message : 'Could not validate the file.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="shell">
      <header>
        <strong>FieldOps AI</strong>
        <span className="badge">Shipment validation · Review before import</span>
      </header>

      <section className="intro">
        <p className="eyebrow">LOGISTICS DATA INTEGRATION</p>
        <h1>Find the exceptions.<br />Understand every row.</h1>
        <p className="subtitle">
          Validate shipment data before importing it into an operational system.
        </p>
      </section>

      <div className="workspace">
        <form className="panel" onSubmit={validate}>
          <p className="eyebrow">01 / UPLOAD</p>
          <h2>Check a shipment CSV</h2>
          <label htmlFor="shipment-file">Shipment file</label>
          <input
            id="shipment-file"
            type="file"
            accept=".csv,text/csv"
            disabled={busy}
            onChange={(event) => {
              setFile(event.target.files?.[0] ?? null)
              setResult(null)
              setError('')
            }}
          />
          <p className="muted">UTF-8 CSV · Up to 1 MB</p>
          <p className="muted">
            Required columns: shipment_id, destination, status,
            expected_delivery.
          </p>
          <label className="mapping-toggle">
            <input
              type="checkbox"
              checked={customMapping}
              disabled={busy}
              onChange={(event) => {
                setCustomMapping(event.target.checked)
                setResult(null)
                setError('')
              }}
            />
            Map customer column names
          </label>

          {customMapping && (
            <MappingFields
              mapping={mapping}
              disabled={busy}
              onChange={(next) => {
                setMapping(next)
                setResult(null)
                setError('')
              }}
            />
          )}

          <SuggestMappingButton
            key={file ? `${file.name}-${file.size}-${file.lastModified}` : 'empty'}
            file={file}
            busy={busy}
            onBusy={setBusy}
            onApply={(next) => {
              setMapping(next)
              setCustomMapping(true)
              setResult(null)
              setError('')
            }}
          />

          <button disabled={!file || busy}>
            {busy ? 'Validating…' : 'Validate shipments →'}
          </button>
          <p className="muted">
            Validation only. Uploaded shipments are not saved.
          </p>
          {error && <p className="error" role="alert">{error}</p>}
          <span className="sr-only" role="status">
            {busy ? 'Validating shipment data.' : result ? 'Validation complete.' : ''}
          </span>
        </form>

        <section className="results" aria-label="Validation results">
          {!result ? (
            <div className="panel">
              <p className="eyebrow">02 / RESULTS</p>
              <h2>Your validation report will appear here.</h2>
              <p className="muted">
                Each rejected row includes the reason it could not be accepted.
              </p>
            </div>
          ) : (
            <>
              <div className="panel">
                <p className="eyebrow">{reportLabel}</p>
                <h2>
                  {result.accepted_count} accepted · {result.rejected_count} rejected
                </h2>
                <p className="muted">
                  Row numbers count CSV records, including the header.
                  No shipments were saved.
                </p>
              </div>

              <div className="panel">
                <h2>Exceptions requiring review</h2>
                {result.rejected.length === 0 ? (
                  <p>No rows were rejected.</p>
                ) : (
                  result.rejected.map((row) => (
                    <article className="exception" key={row.row}>
                      <strong>Row {row.row}</strong>
                      <ul>
                        {row.errors.map((message) => (
                          <li key={message}>{message}</li>
                        ))}
                      </ul>
                    </article>
                  ))
                )}
              </div>

              <div className="panel">
                <h2>Accepted shipments</h2>
                {result.accepted.length === 0 ? (
                  <p>No rows passed validation.</p>
                ) : (
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Shipment</th>
                          <th>Destination</th>
                          <th>Status</th>
                          <th>Expected delivery</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.accepted.map(({ row, shipment }) => (
                          <tr key={row}>
                            <td>{shipment.shipment_id}</td>
                            <td>{shipment.destination}</td>
                            <td>{shipment.status}</td>
                            <td>{shipment.expected_delivery}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>

      <ReportHistory
        file={file}
        mapping={customMapping ? mapping : null}
        busy={busy}
        onBusy={setBusy}
        onOpen={(report, label) => {
          setResult(report)
          setReportLabel(label)
          setError('')
          window.scrollTo({ top: 0, behavior: 'smooth' })
        }}
      />

      <footer>Local development demo · Review exceptions before import</footer>
    </main>
  )
}
