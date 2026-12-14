import { Card } from '@/components/ui/Card';

interface StatCardProps {
  label: string;
  value: string;
}

export function StatCard({ label, value }: StatCardProps) {
  return (
    <Card>
      <dt className="text-xs font-medium text-slate-600">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-indigo-900 tabular-nums">{value}</dd>
    </Card>
  );
}
