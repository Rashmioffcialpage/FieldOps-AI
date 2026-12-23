import { useEffect, useState } from 'react'
import type { ColumnMapping } from './MappingFields'
import type { ValidationResult } from './App'

type ReportRow = {
  id: string
  created_at: string
  accepted_count: number
  rejected_count: number
}

type Props = {
  file: File | null
  mapping: ColumnMapping | null
  busy: boolean
  onBusy: (value: boolean) => void
  onOpen: (report: ValidationResult, label: string) => void
}

export default function ReportHistory({
  file, mapping, busy, onBusy, onOpen,
}: Props) {
  const [rows, setRows] = useState<ReportRow[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    async function load() {
      try {
        const response = await fetch('/api/imports/reports', {
          signal: controller.signal,
          cache: 'no-store',
        })
        if (!response.ok) throw new Error(`History failed (HTTP ${response.status}).`)
        const data = await response.json()
        if (active) setRows(data.reports)
      } catch (error) {
        if (active) setError(
          error instanceof Error ? error.message : 'Could not load history.',
        )
      }
    }

    void load()
    return () => {
      active = false
      controller.abort()
    }
  }, [revision])

  async function perform(action: () => Promise<void>) {
    onBusy(true)
    setError('')
    setMessage('')
    try {
      await action()
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Report request failed.')
    } finally {
      onBusy(false)
    }
  }

  async function save() {
    if (!file || busy) return
    await perform(async () => {
      const body = new FormData()
      body.append('file', file)
      if (mapping) body.append('mapping', JSON.stringify(mapping))

      const response = await fetch('/api/imports/reports', {
        method: 'POST',
        body,
        signal: AbortSignal.timeout(20_000),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(
        typeof data.detail === 'string' ? data.detail : 'Could not save report.',
      )
      onOpen(data.report, 'Saved validation report')
      setMessage('Report saved locally. No operational shipments were imported.')
      setRevision((value) => value + 1)
    })
  }

  async function open(id: string) {
    if (busy) return
    await perform(async () => {
      const response = await fetch(`/api/imports/reports/${id}`, {
        cache: 'no-store',
        signal: AbortSignal.timeout(15_000),
      })
      if (!response.ok) throw new Error(`Could not open report (HTTP ${response.status}).`)
      const data = await response.json()
      onOpen(
        data.report,
        `Saved report · ${new Date(data.created_at).toLocaleString()}`,
      )
      setMessage('Saved report opened. No Gemini request was made.')
    })
  }

  return (
    <section className="panel report-history">
      <p className="eyebrow">SAVED VALIDATION REPORTS</p>
      <h2>Reopen your results</h2>
      <p className="muted">
        Saving revalidates the selected file with the current mappings.
        Reports include accepted shipment values and rejection reasons.
        This local demo has no account isolation.
      </p>
      <div className="report-actions">
        <button type="button" disabled={!file || busy} onClick={() => void save()}>
          Validate and save selected file
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => {
            setError('')
            setRevision((value) => value + 1)
          }}
        >
          Refresh history
        </button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {rows.length === 0 && <p className="muted">No reports loaded.</p>}
      {rows.map((row) => (
        <article className="exception" key={row.id}>
          <p>
            {row.accepted_count} accepted · {row.rejected_count} rejected
            {' · '}{new Date(row.created_at).toLocaleString()}
          </p>
          <button type="button" disabled={busy} onClick={() => void open(row.id)}>
            Open saved report
          </button>
        </article>
      ))}
    </section>
  )
}
