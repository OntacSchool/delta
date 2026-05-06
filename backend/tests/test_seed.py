from sqlmodel import select

from backend.app.storage.db import session_scope
from backend.app.storage.models import Pricing, Rule, Sample, Threshold
from backend.app.storage.seed import seed_all


def test_seed_populates_tables():
    with session_scope() as s:
        assert len(s.exec(select(Pricing)).all()) >= 3
        assert len(s.exec(select(Rule)).all()) >= 4
        assert len(s.exec(select(Sample)).all()) == 6
        assert s.get(Threshold, "tier_cutoffs") is not None


def test_seed_idempotent():
    with session_scope() as s:
        n_before = len(s.exec(select(Sample)).all())
        n_pricing = len(s.exec(select(Pricing)).all())
    seed_all(force=False)
    with session_scope() as s:
        assert len(s.exec(select(Sample)).all()) == n_before
        assert len(s.exec(select(Pricing)).all()) == n_pricing
