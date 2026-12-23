export type ColumnMapping = {
  shipment_id: string
  destination: string
  status: string
  expected_delivery: string
}

export const initialMapping: ColumnMapping = {
  shipment_id: 'tracking_number',
  destination: 'delivery_city',
  status: 'delivery_state',
  expected_delivery: 'eta',
}

type Props = {
  mapping: ColumnMapping
  disabled: boolean
  onChange: (mapping: ColumnMapping) => void
}

export default function MappingFields({ mapping, disabled, onChange }: Props) {
  return (
    <fieldset disabled={disabled} className="mapping-fields">
      <legend>Review source columns</legend>
      <p className="muted">
        Enter the exact CSV column for each shipment field.
        Review each match, including any AI suggestions, before validating.
        Unmapped columns are excluded from validation.
      </p>
      {(Object.keys(mapping) as (keyof ColumnMapping)[]).map((target) => (
        <label key={target}>
          {target}
          <input
            type="text"
            required
            value={mapping[target]}
            onChange={(event) => onChange({
              ...mapping,
              [target]: event.target.value,
            })}
          />
        </label>
      ))}
    </fieldset>
  )
}
