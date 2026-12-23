import { useState } from 'react'
import type { ColumnMapping } from './MappingFields'

type Props = {
  file: File | null
  busy: boolean
  onBusy: (busy: boolean) => void
  onApply: (mapping: ColumnMapping) => void
}

export default function SuggestMappingButton({
  file, busy, onBusy, onApply,
}: Props) {
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function suggest() {
    if (!file || busy) return
    setMessage('')
    setError('')

    if (file.size > 1_000_000) {
      setError('Choose a CSV no larger than 1 MB.')
      return
    }

    onBusy(true)
    try {
      const body = new FormData()
      body.append('file', file)

      const response = await fetch('/api/imports/suggest-mapping', {
        method: 'POST',
        body,
        signal: AbortSignal.timeout(30_000),
      })
      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : `Suggestion failed (HTTP ${response.status}).`,
        )
      }

      const proposal = data.proposal
      const mapping: ColumnMapping = {
        shipment_id: proposal.mapping.shipment_id ?? '',
        destination: proposal.mapping.destination ?? '',
        status: proposal.mapping.status ?? '',
        expected_delivery: proposal.mapping.expected_delivery ?? '',
      }

      onApply(mapping)
      setMessage(proposal.explanation)
    } catch (error) {
      setError(
        error instanceof Error ? error.message : 'Could not suggest mappings.',
      )
    } finally {
      onBusy(false)
    }
  }

  return (
    <section className="suggestion">
      <button type="button" disabled={!file || busy} onClick={suggest}>
        Suggest mappings with Gemini
      </button>
      <p className="muted">
        Sends column names to Gemini and uses API quota.
        Shipment rows stay with your local API.
        Review suggested matches and fill any blank fields before validating.
      </p>
      {message && <p role="status">{message}</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}
