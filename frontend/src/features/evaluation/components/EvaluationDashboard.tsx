import { useEvaluationReport } from '../hooks/useEvaluationReport';
import { EvaluationReportView } from './EvaluationReportView';

const EMPTY_MESSAGE = 'No evaluation report yet. Run the evaluate_visits job.';

export function EvaluationDashboard() {
  const { data, isPending, isError, error } = useEvaluationReport();

  if (isPending) {
    return (
      <p role="status" className="text-sm text-slate-600">
        Loading evaluation report...
      </p>
    );
  }

  if (isError) {
    return (
      <div role="alert" className="rounded-lg border border-red-300 bg-red-50 p-4 text-red-900">
        <p className="text-sm font-medium">Could not load the evaluation report</p>
        <p className="mt-1 text-sm">{error.message}</p>
      </div>
    );
  }

  if (data === null) {
    return (
      <p
        role="status"
        className="rounded-lg border border-dashed border-slate-300 bg-white p-6 text-center text-slate-700"
      >
        {EMPTY_MESSAGE}
      </p>
    );
  }

  return (
    <section aria-labelledby="evaluation-heading" className="space-y-4">
      <h2 id="evaluation-heading" className="text-lg font-semibold">
        Evaluation report
      </h2>
      <EvaluationReportView report={data} />
    </section>
  );
}
