import type { PhysicianCodes } from '../types/caseCoding';

export interface PhysicianComparison {
  union: string[];
  missed: string[];
}

export function comparePhysicianCodes(
  predictedCodes: readonly string[],
  physicianCodes: PhysicianCodes,
): PhysicianComparison {
  const union = [...new Set(Object.values(physicianCodes).flat())].sort();
  const predicted = new Set(predictedCodes);
  return { union, missed: union.filter((code) => !predicted.has(code)) };
}

export function hasPhysicianCodes(physicianCodes: PhysicianCodes): boolean {
  return Object.values(physicianCodes).some((codes) => codes.length > 0);
}
