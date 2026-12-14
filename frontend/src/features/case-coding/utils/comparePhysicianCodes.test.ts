import { comparePhysicianCodes, hasPhysicianCodes } from './comparePhysicianCodes';

describe('comparePhysicianCodes', () => {
  const physicianCodes = {
    DR_A: ['E87.6', 'H52.4'],
    DR_B: ['E87.6'],
    DR_C: ['I10', 'H52.4'],
  };

  it('returns the sorted, de-duplicated union of physician codes', () => {
    expect(comparePhysicianCodes([], physicianCodes).union).toEqual(['E87.6', 'H52.4', 'I10']);
  });

  it('lists physician codes that were not predicted', () => {
    expect(comparePhysicianCodes(['E87.6', 'Z99.9'], physicianCodes).missed).toEqual([
      'H52.4',
      'I10',
    ]);
  });

  it('reports nothing missed when every physician code was predicted', () => {
    expect(comparePhysicianCodes(['E87.6', 'H52.4', 'I10'], physicianCodes).missed).toEqual([]);
  });

  it('handles an empty physician map', () => {
    expect(comparePhysicianCodes(['E87.6'], {})).toEqual({ union: [], missed: [] });
  });
});

describe('hasPhysicianCodes', () => {
  it('is false for unlabelled visits and empty code lists', () => {
    expect(hasPhysicianCodes({})).toBe(false);
    expect(hasPhysicianCodes({ DR_A: [] })).toBe(false);
  });

  it('is true when any physician has a code', () => {
    expect(hasPhysicianCodes({ DR_A: [], DR_B: ['I10'] })).toBe(true);
  });
});
