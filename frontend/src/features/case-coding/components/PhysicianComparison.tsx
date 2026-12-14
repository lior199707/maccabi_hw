import type { PhysicianCodes } from '../types/caseCoding';

interface PhysicianComparisonProps {
  physicianCodes: PhysicianCodes;
  missedCodes: readonly string[];
}

export function PhysicianComparison({ physicianCodes, missedCodes }: PhysicianComparisonProps) {
  return (
    <section aria-labelledby="physician-heading" className="space-y-3">
      <h2 id="physician-heading" className="text-lg font-semibold">
        Comparison with physicians
      </h2>
      <div>
        <h3 className="text-sm font-medium text-slate-800">Missed physician codes</h3>
        {missedCodes.length === 0 ? (
          <p className="mt-1 text-sm text-slate-700">None</p>
        ) : (
          <ul aria-label="Missed physician codes" className="mt-1 flex flex-wrap gap-2">
            {missedCodes.map((code) => (
              <li
                key={code}
                className="rounded-md bg-amber-100 px-2 py-0.5 font-mono text-sm text-amber-900"
              >
                {code}
              </li>
            ))}
          </ul>
        )}
      </div>
      <table className="w-full border-collapse text-sm">
        <caption className="pb-1 text-start text-sm font-medium text-slate-800">
          Codes by physician
        </caption>
        <thead>
          <tr className="border-b border-slate-300 text-start text-slate-600">
            <th scope="col" className="py-1 pe-3 text-start font-medium">
              Physician
            </th>
            <th scope="col" className="py-1 text-start font-medium">
              Codes
            </th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(physicianCodes).map(([physician, codes]) => (
            <tr key={physician} className="border-b border-slate-200">
              <th scope="row" className="py-1 pe-3 text-start font-medium">
                {physician}
              </th>
              <td className="py-1 font-mono">{codes.length > 0 ? codes.join(', ') : 'none'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
