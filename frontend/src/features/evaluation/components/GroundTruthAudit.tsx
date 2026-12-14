import type { EvaluationReport } from '../types/evaluation';
import { AUDIT_KIND_LABELS, labelFor } from '../utils/evaluationLabels';
import { ReportTable } from './ReportTable';

interface GroundTruthAuditProps {
  audit: EvaluationReport['ground_truth_audit'];
}

export function GroundTruthAudit({ audit }: GroundTruthAuditProps) {
  const contradictions = audit.visits_with_contradiction;

  return (
    <div className="space-y-3">
      <ReportTable
        caption="Ground truth audit"
        rowHeader="Disagreement kind"
        columns={['Count']}
        rows={Object.entries(audit.disagreements_by_kind).map(([kind, count]) => ({
          key: kind,
          label: labelFor(AUDIT_KIND_LABELS, kind),
          cells: [String(count)],
        }))}
      />
      <p className="text-sm text-slate-700">
        Visits with a contradiction:{' '}
        {contradictions.length === 0 ? (
          'none'
        ) : (
          <span className="font-mono">{contradictions.join(', ')}</span>
        )}
      </p>
    </div>
  );
}
