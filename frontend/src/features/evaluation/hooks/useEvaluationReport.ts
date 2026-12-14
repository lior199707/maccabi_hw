import { useQuery } from '@tanstack/react-query';
import { evaluationRepository } from '../api/repository';
import { evaluationKeys } from './evaluationKeys';

export function useEvaluationReport() {
  return useQuery({
    queryKey: evaluationKeys.report(),
    queryFn: () => evaluationRepository.getReport(),
  });
}
