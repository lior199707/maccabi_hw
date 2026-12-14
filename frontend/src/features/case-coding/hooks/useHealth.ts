import { useQuery } from '@tanstack/react-query';
import { caseCodingRepository } from '../api/repository';
import { caseCodingKeys } from './caseCodingKeys';

const HEALTH_REFETCH_INTERVAL_MS = 30_000;

export function useHealth() {
  return useQuery({
    queryKey: caseCodingKeys.health(),
    queryFn: () => caseCodingRepository.getHealth(),
    refetchInterval: HEALTH_REFETCH_INTERVAL_MS,
  });
}
