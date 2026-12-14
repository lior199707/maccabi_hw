import { CaseCodingWorkspace } from '@/features/case-coding/components/CaseCodingWorkspace';
import { HealthStatus } from '@/features/case-coding/components/HealthStatus';

export function CaseCodingPage() {
  return (
    <div className="space-y-6">
      <HealthStatus />
      <CaseCodingWorkspace />
    </div>
  );
}
