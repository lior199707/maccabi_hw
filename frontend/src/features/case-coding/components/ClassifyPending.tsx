import { useElapsedSeconds } from '../hooks/useElapsedSeconds';

export function ClassifyPending() {
  const elapsed = useElapsedSeconds();

  return (
    <div
      role="status"
      className="flex items-center gap-3 rounded-lg border border-indigo-200 bg-indigo-50 p-4 text-indigo-950"
    >
      <span
        aria-hidden="true"
        className="size-5 animate-spin rounded-full border-2 border-indigo-700 border-t-transparent"
      />
      <p className="text-sm">
        Analyzing the visit note with local models. This can take from several seconds to a few
        minutes. <span className="font-medium">Elapsed: {elapsed}s</span>
      </p>
    </div>
  );
}
