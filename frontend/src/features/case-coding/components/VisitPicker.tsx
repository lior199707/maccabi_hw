import { useState } from 'react';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useVisits } from '../hooks/useVisits';
import type { Visit, VisitScope } from '../types/caseCoding';
import { DEFAULT_VISIT_SCOPE, SELECTABLE_VISIT_SCOPES } from '../utils/caseLabels';

const SCOPE_FIELD_ID = 'visit-scope';
const FILTER_FIELD_ID = 'visit-filter';
const VISIT_FIELD_ID = 'visit-select';

function isVisitScope(value: string): value is VisitScope {
  return SELECTABLE_VISIT_SCOPES.some((scope) => scope.value === value);
}

interface VisitPickerProps {
  selectedVisitId: string | null;
  disabled: boolean;
  onSelect: (visit: Visit) => void;
}

export function VisitPicker({ selectedVisitId, disabled, onSelect }: VisitPickerProps) {
  const [scope, setScope] = useState<VisitScope>(DEFAULT_VISIT_SCOPE);
  const [filter, setFilter] = useState('');
  const visits = useVisits(scope);

  const normalizedFilter = filter.trim().toLowerCase();
  const filtered = (visits.data ?? []).filter((visit) =>
    visit.visit_id.toLowerCase().includes(normalizedFilter),
  );

  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="text-sm font-medium text-slate-800">Load a visit</legend>
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <label htmlFor={SCOPE_FIELD_ID} className="text-xs text-slate-600">
            Scope
          </label>
          <Select
            id={SCOPE_FIELD_ID}
            value={scope}
            onChange={(event) => {
              const next = event.target.value;
              if (isVisitScope(next)) setScope(next);
            }}
          >
            {SELECTABLE_VISIT_SCOPES.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <label htmlFor={FILTER_FIELD_ID} className="text-xs text-slate-600">
            Filter visit ids
          </label>
          <Input
            id={FILTER_FIELD_ID}
            type="search"
            value={filter}
            placeholder="For example V01"
            onChange={(event) => setFilter(event.target.value)}
          />
        </div>
        <div>
          <label htmlFor={VISIT_FIELD_ID} className="text-xs text-slate-600">
            Visit
          </label>
          <Select
            id={VISIT_FIELD_ID}
            value={selectedVisitId ?? ''}
            disabled={visits.isPending || visits.isError}
            onChange={(event) => {
              const visit = filtered.find((item) => item.visit_id === event.target.value);
              if (visit) onSelect(visit);
            }}
          >
            <option value="">Select a visit</option>
            {filtered.map((visit) => (
              <option key={visit.visit_id} value={visit.visit_id}>
                {visit.visit_id}
              </option>
            ))}
          </Select>
        </div>
      </div>
      {visits.isPending ? (
        <p role="status" className="text-xs text-slate-600">
          Loading visits...
        </p>
      ) : null}
      {visits.isError ? (
        <p role="alert" className="text-sm text-red-700">
          Could not load visits: {visits.error.message}
        </p>
      ) : null}
      {visits.isSuccess && visits.data.length === 0 ? (
        <p className="text-xs text-slate-600">No visits in this scope.</p>
      ) : null}
      {visits.isSuccess && visits.data.length > 0 && filtered.length === 0 ? (
        <p className="text-xs text-slate-600">No visit ids match the filter.</p>
      ) : null}
    </fieldset>
  );
}
