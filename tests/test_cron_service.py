from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.asyncio
async def test_cron_service_add_and_run_every_job(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import nanobot.cron.service as cron_mod
    from nanobot.cron.service import CronService
    from nanobot.cron.types import CronSchedule

    # Deterministic time progression (ms)
    t = {"now": 1_000_000}

    def _fake_now_ms() -> int:
        return t["now"]

    monkeypatch.setattr(cron_mod, "_now_ms", _fake_now_ms)

    store = tmp_path / "jobs.json"

    ran: list[str] = []

    async def on_job(job) -> str | None:
        ran.append(job.id)
        return "ok"

    svc = CronService(store_path=store, on_job=on_job)

    job = svc.add_job(
        name="ping",
        schedule=CronSchedule(kind="every", every_ms=5_000),
        message="hello",
    )
    assert job.state.next_run_at_ms == 1_005_000

    # Manual run should execute immediately regardless of next_run_at_ms
    t["now"] = 1_001_000
    ok = await svc.run_job(job.id)
    assert ok is True
    assert ran == [job.id]
    assert job.state.last_status == "ok"
    assert job.state.last_run_at_ms == 1_001_000

    # Next run computed from "now" after execution
    assert job.state.next_run_at_ms == 1_006_000

    # Store should be persisted
    assert store.exists()
    svc2 = CronService(store_path=store)
    jobs2 = svc2.list_jobs(include_disabled=True)
    assert len(jobs2) == 1
    assert jobs2[0].id == job.id


@pytest.mark.asyncio
async def test_cron_service_at_job_disables_or_deletes_after_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import nanobot.cron.service as cron_mod
    from nanobot.cron.service import CronService
    from nanobot.cron.types import CronSchedule

    t = {"now": 10_000}

    def _fake_now_ms() -> int:
        return t["now"]

    monkeypatch.setattr(cron_mod, "_now_ms", _fake_now_ms)

    store = tmp_path / "jobs.json"

    async def on_job(job) -> str | None:
        return "ok"

    svc = CronService(store_path=store, on_job=on_job)

    # One-shot job: should disable after run by default
    j1 = svc.add_job(
        name="once",
        schedule=CronSchedule(kind="at", at_ms=11_000),
        message="do once",
        delete_after_run=False,
    )
    assert j1.enabled is True
    assert j1.state.next_run_at_ms == 11_000

    t["now"] = 10_500
    ok = await svc.run_job(j1.id)
    assert ok is True
    assert j1.enabled is False
    assert j1.state.next_run_at_ms is None

    # One-shot job: delete after run
    j2 = svc.add_job(
        name="once-delete",
        schedule=CronSchedule(kind="at", at_ms=12_000),
        message="do once then delete",
        delete_after_run=True,
    )
    t["now"] = 11_000
    ok2 = await svc.run_job(j2.id)
    assert ok2 is True

    jobs = svc.list_jobs(include_disabled=True)
    ids = {j.id for j in jobs}
    assert j1.id in ids
    assert j2.id not in ids

