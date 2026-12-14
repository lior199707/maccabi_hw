import { formatDecimal, formatPercent } from '@/lib/utils/formatMetric';
import type { EvaluationReport } from '../types/evaluation';
import {
  METHOD_LABELS,
  REVIEW_FLAG_LABELS,
  TRAINING_EXPOSURE_LABELS,
  labelFor,
} from '../utils/evaluationLabels';
import { GroundTruthAudit } from './GroundTruthAudit';
import { ReportTable } from './ReportTable';
import { StatCard } from './StatCard';

interface EvaluationReportViewProps {
  report: EvaluationReport;
}

export function EvaluationReportView({ report }: EvaluationReportViewProps) {
  const levels = [
    { key: 'full_code', label: 'Full code', metrics: report.full_code },
    { key: 'category', label: '3-character category', metrics: report.category },
  ];

  return (
    <div className="space-y-8">
      <dl aria-label="Headline metrics" className="grid grid-cols-2 gap-3 md:grid-cols-3">
        <StatCard label="Visits" value={report.visits.toLocaleString('en-US')} />
        <StatCard label="Gold codes" value={report.gold_codes.toLocaleString('en-US')} />
        <StatCard label="Micro F1 (full code)" value={formatPercent(report.full_code.micro.f1)} />
        <StatCard label="Micro F1 (category)" value={formatPercent(report.category.micro.f1)} />
        <StatCard
          label="Exact match (full code)"
          value={formatPercent(report.full_code.exact_match_ratio)}
        />
        <StatCard label="Candidate recall" value={formatPercent(report.candidate_recall)} />
      </dl>

      <ReportTable
        caption="Full code vs 3-character category"
        rowHeader="Level"
        columns={[
          'Micro precision',
          'Micro recall',
          'Micro F1',
          'Macro F1',
          'Exact match',
          'Mean Jaccard',
        ]}
        rows={levels.map(({ key, label, metrics }) => ({
          key,
          label,
          cells: [
            formatPercent(metrics.micro.precision),
            formatPercent(metrics.micro.recall),
            formatPercent(metrics.micro.f1),
            formatPercent(metrics.macro.f1),
            formatPercent(metrics.exact_match_ratio),
            formatPercent(metrics.mean_jaccard),
          ],
        }))}
      />

      <ReportTable
        caption="Recall by training exposure"
        rowHeader="Code group"
        columns={['Gold codes', 'Recall']}
        rows={Object.entries(report.recall_by_training_exposure).map(([key, bucket]) => ({
          key,
          label: labelFor(TRAINING_EXPOSURE_LABELS, key),
          cells: [bucket.gold_codes.toLocaleString('en-US'), formatPercent(bucket.recall)],
        }))}
      />

      <ReportTable
        caption="Precision by method"
        rowHeader="Method"
        columns={['Predictions', 'Precision']}
        rows={Object.entries(report.precision_by_method).map(([key, bucket]) => ({
          key,
          label: labelFor(METHOD_LABELS, key),
          cells: [bucket.predictions.toLocaleString('en-US'), formatPercent(bucket.precision)],
        }))}
      />

      <ReportTable
        caption="Precision by manual-handling flag"
        rowHeader="Status"
        columns={['Predictions', 'Precision']}
        rows={Object.entries(report.precision_by_review_flag).map(([key, bucket]) => ({
          key,
          label: labelFor(REVIEW_FLAG_LABELS, key),
          cells: [bucket.predictions.toLocaleString('en-US'), formatPercent(bucket.precision)],
        }))}
      />

      <ReportTable
        caption="Score calibration"
        rowHeader="Method"
        columns={[
          'Predictions',
          'Brier score',
          'Expected calibration error',
          'Mean score when correct',
          'Mean score when wrong',
        ]}
        rows={Object.entries(report.score_calibration).map(([key, bucket]) => ({
          key,
          label: labelFor(METHOD_LABELS, key),
          cells: [
            bucket.count.toLocaleString('en-US'),
            formatDecimal(bucket.brier_score),
            formatDecimal(bucket.expected_calibration_error),
            formatPercent(bucket.mean_confidence_when_correct),
            formatPercent(bucket.mean_confidence_when_wrong),
          ],
        }))}
      />

      <ReportTable
        caption="Physician recall of the union"
        rowHeader="Physician"
        columns={['Recall']}
        rows={Object.entries(report.physician_recall_of_union).map(([physician, recall]) => ({
          key: physician,
          label: physician,
          cells: [formatPercent(recall)],
        }))}
      />

      <GroundTruthAudit audit={report.ground_truth_audit} />
    </div>
  );
}
