import type { ClassifyResponse, HealthResponse, Prediction, Visit } from '../types/caseCoding';

export const mockHealth: HealthResponse = {
  status: 'ok',
  llm_model: 'gemma3:12b',
  embedding_model: 'BAAI/bge-m3',
  reranker_enabled: true,
  indexed_codes: 36449,
  review_score_threshold: 0.7,
};

export const mockLabelledPrediction: Prediction = {
  code: 'E87.6',
  score: 0.93,
  evidence: 'היפוקלמיה קלה\nמתן אשלגן',
  description: 'E87.6 Hypokalemia [Endocrine, nutritional and metabolic diseases (E00-E89)]',
  method: 'labelled_example',
  needs_review: false,
  details: {
    problem_text: 'היפוקלמיה קלה\nמתן אשלגן',
    example_similarity: 0.93,
    example_visit_id: 'V0412',
    diagnosis_term: null,
    vote_agreement: null,
    retrieval_rank: null,
    reasoning: null,
  },
};

export const mockLlmPrediction: Prediction = {
  code: 'H10.13',
  score: 0.5,
  evidence: 'דלקת לחמית אלרגית',
  description: 'H10.13 Acute atopic conjunctivitis',
  method: 'llm_selection',
  needs_review: true,
  details: {
    problem_text: 'דלקת לחמית אלרגית',
    example_similarity: null,
    example_visit_id: null,
    diagnosis_term: 'allergic conjunctivitis',
    vote_agreement: 0.5,
    retrieval_rank: 2,
    reasoning: 'The note describes allergic conjunctivitis.',
  },
};

export const mockClassifyResponse: ClassifyResponse = {
  visit_id: 'V0123',
  predictions: [mockLabelledPrediction, mockLlmPrediction],
  candidate_codes: ['E87.6', 'H10.13'],
};

export const mockVisit: Visit = {
  visit_id: 'V0006',
  note_text: 'חולה עם היפוקלמיה',
  split: 'test',
  physician_codes: {
    DR_A: ['E87.6', 'H52.4'],
    DR_B: ['E87.6'],
    DR_C: ['H52.4', 'I10'],
  },
};
