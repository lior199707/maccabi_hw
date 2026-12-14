import { Badge } from '@/components/ui/Badge';
import { formatPercent } from '@/lib/utils/formatMetric';
import { useHealth } from '../hooks/useHealth';

export function HealthStatus() {
  const { data, isPending, isError } = useHealth();

  if (isPending) {
    return (
      <p role="status" className="text-sm text-slate-600">
        Checking backend...
      </p>
    );
  }

  if (isError) {
    return (
      <p role="alert">
        <Badge tone="danger">Backend unavailable</Badge>
      </p>
    );
  }

  return (
    <dl
      aria-label="Backend status"
      className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-700"
    >
      <Badge tone="success">Backend {data.status}</Badge>
      <div className="flex gap-1">
        <dt className="font-medium">LLM</dt>
        <dd className="font-mono">{data.llm_model}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="font-medium">Embeddings</dt>
        <dd className="font-mono">{data.embedding_model}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="font-medium">Reranker</dt>
        <dd>{data.reranker_enabled ? 'on' : 'off'}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="font-medium">Indexed codes</dt>
        <dd>{data.indexed_codes.toLocaleString('en-US')}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="font-medium">Review threshold</dt>
        <dd>{formatPercent(data.review_score_threshold, 0)}</dd>
      </div>
    </dl>
  );
}
