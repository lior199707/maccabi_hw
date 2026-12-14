import { formatPercent } from '@/lib/utils/formatMetric';
import type { PredictionDetails } from '../types/caseCoding';

export interface DetailEntry {
  label: string;
  value: string;
  multiline: boolean;
}

export function buildDetailEntries(details: PredictionDetails): DetailEntry[] {
  const entries: DetailEntry[] = [
    { label: 'Problem text', value: details.problem_text, multiline: true },
  ];
  if (details.example_visit_id !== null) {
    entries.push({ label: 'Precedent visit', value: details.example_visit_id, multiline: false });
  }
  if (details.example_similarity !== null) {
    entries.push({
      label: 'Similarity to precedent',
      value: formatPercent(details.example_similarity, 0),
      multiline: false,
    });
  }
  if (details.diagnosis_term !== null) {
    entries.push({ label: 'Diagnosis term', value: details.diagnosis_term, multiline: false });
  }
  if (details.vote_agreement !== null) {
    entries.push({
      label: 'Vote agreement',
      value: formatPercent(details.vote_agreement, 0),
      multiline: false,
    });
  }
  if (details.retrieval_rank !== null) {
    entries.push({
      label: 'Candidate rank',
      value: `#${details.retrieval_rank}`,
      multiline: false,
    });
  }
  if (details.reasoning !== null) {
    entries.push({ label: 'Reasoning', value: details.reasoning, multiline: false });
  }
  return entries;
}
