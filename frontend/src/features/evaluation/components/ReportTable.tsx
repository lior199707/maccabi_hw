export interface ReportTableRow {
  key: string;
  label: string;
  cells: readonly string[];
}

interface ReportTableProps {
  caption: string;
  rowHeader: string;
  columns: readonly string[];
  rows: readonly ReportTableRow[];
}

export function ReportTable({ caption, rowHeader, columns, rows }: ReportTableProps) {
  return (
    <section aria-label={caption} className="space-y-2">
      <h2 className="text-lg font-semibold">{caption}</h2>
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full border-collapse text-sm">
          <caption className="sr-only">{caption}</caption>
          <thead>
            <tr className="border-b border-slate-300 bg-slate-50 text-slate-700">
              <th scope="col" className="px-3 py-2 text-start font-medium">
                {rowHeader}
              </th>
              {columns.map((column) => (
                <th key={column} scope="col" className="px-3 py-2 text-end font-medium">
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key} className="border-b border-slate-200 last:border-b-0">
                <th scope="row" className="px-3 py-2 text-start font-medium">
                  {row.label}
                </th>
                {row.cells.map((cell, index) => (
                  <td key={columns[index]} className="px-3 py-2 text-end tabular-nums">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
