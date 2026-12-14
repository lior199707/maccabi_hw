import { useMutation } from '@tanstack/react-query';
import { caseCodingRepository } from '../api/repository';
import type { ClassifyRequest } from '../types/caseCoding';
import { caseCodingKeys } from './caseCodingKeys';

export function useClassifyCase() {
  return useMutation({
    mutationKey: caseCodingKeys.classify(),
    mutationFn: (payload: ClassifyRequest) => caseCodingRepository.classifyCase(payload),
  });
}
