from __future__ import annotations

import hashlib
from enum import StrEnum

_HASH_BUCKETS = 1000


class Split(StrEnum):
    TRAIN = "train"
    TEST = "test"


def split_of(visit_id: str, test_share: float) -> Split:
    """Deterministic assignment from the id alone: stable across runs, machines and row order."""
    bucket = int(hashlib.sha256(visit_id.encode()).hexdigest(), 16) % _HASH_BUCKETS
    return Split.TEST if bucket < test_share * _HASH_BUCKETS else Split.TRAIN
