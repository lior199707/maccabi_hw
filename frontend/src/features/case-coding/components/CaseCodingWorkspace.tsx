import { useState } from 'react';
import { toast } from 'sonner';
import { useClassifyCase } from '../hooks/useClassifyCase';
import type { ClassifyRequest, Visit } from '../types/caseCoding';
import { CaseForm } from './CaseForm';
import { ClassifyError } from './ClassifyError';
import { ClassifyPending } from './ClassifyPending';
import { PredictionResults } from './PredictionResults';

export function CaseCodingWorkspace() {
  const classify = useClassifyCase();
  const [selectedVisit, setSelectedVisit] = useState<Visit | null>(null);
  const [submittedVisit, setSubmittedVisit] = useState<Visit | null>(null);

  const handleSubmit = (payload: ClassifyRequest) => {
    setSubmittedVisit(selectedVisit);
    classify.mutate(payload, {
      onSuccess: (result) => {
        toast.success(`Suggested ${result.predictions.length} code(s)`);
      },
      onError: (error) => {
        toast.error(error.message);
      },
    });
  };

  return (
    <div className="space-y-8">
      <CaseForm
        isPending={classify.isPending}
        selectedVisit={selectedVisit}
        onSelectVisit={setSelectedVisit}
        onSubmit={handleSubmit}
      />

      {classify.isPending ? <ClassifyPending /> : null}
      {classify.isError ? <ClassifyError message={classify.error.message} /> : null}
      {classify.isSuccess ? (
        <PredictionResults predictions={classify.data.predictions} visit={submittedVisit} />
      ) : null}
    </div>
  );
}
