import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { formatPercent } from '@/lib/utils/formatMetric';
import type { Prediction } from '../types/caseCoding';
import {
  METHOD_LABELS,
  PHYSICIAN_MATCH_LABELS,
  REVIEW_STATUS_EXPLANATION,
  REVIEW_STATUS_LABELS,
  SCORE_LABELS,
} from '../utils/caseLabels';
import { buildDetailEntries } from '../utils/predictionDetailEntries';

const PERCENT_SCALE = 100;

interface PredictionCardProps {
  prediction: Prediction;
  physicianMatch: boolean | null;
}

export function PredictionCard({ prediction, physicianMatch }: PredictionCardProps) {
  const percent = formatPercent(prediction.score, 0);
  const scoreLabel = SCORE_LABELS[prediction.method];
  const detailEntries = buildDetailEntries(prediction.details);

  return (
    <Card as="article" aria-label={`Code ${prediction.code}`} className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-mono text-2xl font-bold text-indigo-900">{prediction.code}</p>
          <p className="mt-1 text-slate-800">{prediction.description}</p>
        </div>
        <div className="w-full sm:w-52">
          <p className="text-xs text-slate-600">{scoreLabel}</p>
          <p className="text-sm font-semibold">{percent}</p>
          <div
            role="meter"
            aria-label={scoreLabel}
            aria-valuemin={0}
            aria-valuemax={PERCENT_SCALE}
            aria-valuenow={Math.round(prediction.score * PERCENT_SCALE)}
            aria-valuetext={percent}
            className="mt-1 h-2 overflow-hidden rounded-full bg-slate-200"
          >
            <div className="h-full bg-indigo-700" style={{ width: percent }} />
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="info">{METHOD_LABELS[prediction.method]}</Badge>
        {prediction.needs_review ? (
          <>
            <Badge tone="warning">{REVIEW_STATUS_LABELS.manual}</Badge>
            <span className="sr-only">{REVIEW_STATUS_EXPLANATION}</span>
          </>
        ) : (
          <Badge tone="neutral">{REVIEW_STATUS_LABELS.auto}</Badge>
        )}
        {physicianMatch === null ? null : physicianMatch ? (
          <Badge tone="success">{PHYSICIAN_MATCH_LABELS.matches}</Badge>
        ) : (
          <Badge tone="danger">{PHYSICIAN_MATCH_LABELS.missing}</Badge>
        )}
      </div>

      <div className="text-sm">
        <p className="font-medium text-slate-600">Evidence</p>
        <blockquote
          dir="auto"
          className="mt-1 border-s-4 border-indigo-300 bg-slate-50 px-3 py-2 whitespace-pre-line text-slate-900"
        >
          {prediction.evidence}
        </blockquote>
      </div>

      <details className="text-sm">
        <summary className="cursor-pointer font-medium text-indigo-800">Details</summary>
        <dl className="mt-2 space-y-2">
          {detailEntries.map((entry) => (
            <div key={entry.label}>
              <dt className="font-medium text-slate-600">{entry.label}</dt>
              <dd
                dir={entry.multiline ? 'auto' : undefined}
                className={
                  entry.multiline ? 'whitespace-pre-line text-slate-800' : 'text-slate-800'
                }
              >
                {entry.value}
              </dd>
            </div>
          ))}
        </dl>
      </details>
    </Card>
  );
}
