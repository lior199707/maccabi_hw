import { zodResolver } from '@hookform/resolvers/zod';
import { useForm, useWatch } from 'react-hook-form';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Textarea';
import { CASE_TEXT_MAX_LENGTH, caseFormSchema } from '../schemas/caseForm';
import type { CaseFormValues, ClassifyRequest, ValidatedCase, Visit } from '../types/caseCoding';
import { VisitPicker } from './VisitPicker';

const TEXT_FIELD_ID = 'case-text';
const TEXT_ERROR_ID = 'case-text-error';
const TEXT_ROWS = 8;

interface CaseFormProps {
  isPending: boolean;
  selectedVisit: Visit | null;
  onSelectVisit: (visit: Visit | null) => void;
  onSubmit: (payload: ClassifyRequest) => void;
}

export function CaseForm({ isPending, selectedVisit, onSelectVisit, onSubmit }: CaseFormProps) {
  const {
    register,
    handleSubmit,
    setValue,
    control,
    formState: { errors },
  } = useForm<CaseFormValues, unknown, ValidatedCase>({
    resolver: zodResolver(caseFormSchema),
    defaultValues: { text: '' },
  });
  const text = useWatch({ control, name: 'text' });
  const error = errors.text?.message;
  const textField = register('text');

  const handleVisitSelect = (visit: Visit) => {
    setValue('text', visit.note_text, { shouldValidate: true, shouldDirty: true });
    onSelectVisit(visit);
  };

  return (
    <form
      onSubmit={handleSubmit((values) =>
        onSubmit(
          selectedVisit
            ? { visit_id: selectedVisit.visit_id, note_text: values.text }
            : { note_text: values.text },
        ),
      )}
      noValidate
      className="space-y-4"
    >
      <VisitPicker
        selectedVisitId={selectedVisit?.visit_id ?? null}
        disabled={isPending}
        onSelect={handleVisitSelect}
      />
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <label htmlFor={TEXT_FIELD_ID} className="text-sm font-medium text-slate-800">
          Visit note (Hebrew or English)
          {selectedVisit ? (
            <span className="ms-2 font-mono text-xs text-slate-600">{selectedVisit.visit_id}</span>
          ) : null}
        </label>
        <span className="text-xs text-slate-600">
          {text.length.toLocaleString('en-US')} / {CASE_TEXT_MAX_LENGTH.toLocaleString('en-US')}
        </span>
      </div>
      <Textarea
        id={TEXT_FIELD_ID}
        dir="auto"
        rows={TEXT_ROWS}
        placeholder="Pick a visit above or paste a note here"
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? TEXT_ERROR_ID : undefined}
        {...textField}
        onChange={(event) => {
          void textField.onChange(event);
          onSelectVisit(null);
        }}
      />
      {error ? (
        <p id={TEXT_ERROR_ID} role="alert" className="text-sm text-red-700">
          {error}
        </p>
      ) : null}
      <Button type="submit" disabled={isPending}>
        {isPending ? 'Coding...' : 'Assign codes'}
      </Button>
    </form>
  );
}
