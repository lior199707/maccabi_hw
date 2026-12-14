from __future__ import annotations

from app.domain.job_schemas import Job, JobName
from app.jobs.build_index import BuildIndexJob
from app.jobs.classify_visits import ClassifyVisitsJob
from app.jobs.evaluate_visits import EvaluateVisitsJob
from app.jobs.serve_api import ServeApiJob

JOB_REGISTRY: dict[JobName, type[Job]] = {
    JobName.BUILD_INDEX: BuildIndexJob,
    JobName.SERVE_API: ServeApiJob,
    JobName.CLASSIFY_VISITS: ClassifyVisitsJob,
    JobName.EVALUATE_VISITS: EvaluateVisitsJob,
}
