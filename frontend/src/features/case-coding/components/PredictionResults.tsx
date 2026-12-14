import type { Prediction, Visit } from '../types/caseCoding';
import { comparePhysicianCodes, hasPhysicianCodes } from '../utils/comparePhysicianCodes';
import { formatPredictionSummary } from '../utils/predictionSummary';
import { PhysicianComparison } from './PhysicianComparison';
import { PredictionCard } from './PredictionCard';

interface PredictionResultsProps {
  predictions: readonly Prediction[];
  visit: Visit | null;
}

export function PredictionResults({ predictions, visit }: PredictionResultsProps) {
  const comparison =
    visit && hasPhysicianCodes(visit.physician_codes)
      ? comparePhysicianCodes(
          predictions.map((prediction) => prediction.code),
          visit.physician_codes,
        )
      : null;

  return (
    <>
      <section aria-labelledby="codes-heading" className="space-y-3">
        <h2 id="codes-heading" className="text-lg font-semibold">
          Suggested codes
        </h2>
        {predictions.length === 0 ? (
          <p
            role="status"
            className="rounded-lg border border-dashed border-slate-300 bg-white p-6 text-center text-slate-700"
          >
            No codes suggested
          </p>
        ) : (
          <>
            <p className="text-sm text-slate-700">{formatPredictionSummary(predictions)}</p>
            <ul className="space-y-4">
              {predictions.map((prediction) => (
                <li key={prediction.code}>
                  <PredictionCard
                    prediction={prediction}
                    physicianMatch={comparison ? comparison.union.includes(prediction.code) : null}
                  />
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
      {visit && comparison ? (
        <PhysicianComparison
          physicianCodes={visit.physician_codes}
          missedCodes={comparison.missed}
        />
      ) : null}
    </>
  );
}
