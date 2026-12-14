import { useQuery } from '@tanstack/react-query';
import { caseCodingRepository } from '../api/repository';
import type { VisitScope } from '../types/caseCoding';
import { caseCodingKeys } from './caseCodingKeys';

export function useVisits(scope: VisitScope) {
  return useQuery({
    queryKey: caseCodingKeys.visits(scope),
    queryFn: () => caseCodingRepository.getVisits(scope),
  });
}
