import type { EvaluationReport } from '../types/evaluation';

export const mockEvaluationReport: EvaluationReport = {
  visits: 160,
  gold_codes: 254,
  full_code: {
    case_count: 160,
    micro: { precision: 0.7716535433070866, recall: 0.7716535433070866, f1: 0.7716535433070866 },
    macro: { precision: 0.6197718631178707, recall: 0.614702154626109, f1: 0.6152091254752852 },
    exact_match_ratio: 0.66875,
    mean_jaccard: 0.718958333333333,
  },
  category: {
    case_count: 160,
    micro: { precision: 0.8695652173913043, recall: 0.8661417322834646, f1: 0.8678500986193294 },
    macro: { precision: 0.7678571428571429, recall: 0.7716931216931217, f1: 0.7647539015606243 },
    exact_match_ratio: 0.79375,
    mean_jaccard: 0.829375,
  },
  candidate_recall: 0.8818897637795275,
  recall_by_training_exposure: {
    code_has_training_example: { gold_codes: 130, recall: 0.9923076923076923 },
    code_never_seen_in_training: { gold_codes: 124, recall: 0.5403225806451613 },
  },
  precision_by_method: {
    labelled_example: { predictions: 97, precision: 1.0 },
    llm_selection: { predictions: 157, precision: 0.6305732484076433 },
  },
  precision_by_review_flag: {
    False: { predictions: 253, precision: 0.7707509881422925 },
    True: { predictions: 1, precision: 1.0 },
  },
  score_calibration: {
    labelled_example: {
      count: 97,
      brier_score: 0.005688967204007464,
      expected_calibration_error: 0.06953325525773192,
      mean_confidence_when_correct: 0.9304667447422681,
      mean_confidence_when_wrong: null,
    },
    llm_selection: {
      count: 157,
      brier_score: 0.36942675159235666,
      expected_calibration_error: 0.3694267515923567,
      mean_confidence_when_correct: 1.0,
      mean_confidence_when_wrong: 1.0,
    },
  },
  physician_recall_of_union: {
    DR_A: 0.9566929133858267,
    DR_B: 0.937007874015748,
    DR_C: 0.8858267716535433,
  },
  ground_truth_audit: {
    visits_with_contradiction: ['V0382'],
    disagreements_by_kind: { excludes1: 6, unknown_code: 3 },
  },
};
