"""Run upload/storage projection, coach access and compatibility regressions."""
import copy
import json
import os
import unittest
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from app import agent_mcp
from app.models.community_schemas import RunBatchSyncRequest
from app.models.run import Run
from app.routes import runs
from app.services.run_metrics import normalize_metrics
from app.services.run_webhook import build_payload, _encoded, PAYLOAD_LIMIT


def treadmill_metrics():
    # Cruise Intervals: warm-up, three reps with two jogs, cool-down.
    distances = [2500, 2500, 400, 2500, 400, 2500, 2200]
    kinds = ["warmup", "rep", "recovery", "rep", "recovery", "rep", "cooldown"]
    steps, t, d = [], 0, 0
    for index, (distance, kind) in enumerate(zip(distances, kinds)):
        duration = distance / 1000 * (302 if kind == "rep" else 360)
        planned = {"distance_m": distance}
        if kind == "rep":
            planned.update(pace_min_sec_per_km=300, pace_max_sec_per_km=305)
        steps.append({"step_index": index, "type": kind, "planned": planned, "status": "completed",
                      "start_time_s": t, "end_time_s": t + duration,
                      "start_distance_m": d, "end_distance_m": d + distance})
        t, d = t + duration, d + distance
    return {"schema_version": 2, "segments": steps,
            "distance_samples": [{"t": i, "value": i * d / t} for i in range(int(t))],
            "pace_samples": [{"t": i, "value": 302} for i in range(int(t))],
            "treadmill": {
                "reported_speed_samples": [{"t": i, "value": 12} for i in range(int(t))],
                "reported_pace_samples": [{"t": i, "value": 280} for i in range(int(t))],
                "reported_incline_samples": [{"t": i, "value": 1.5} for i in range(int(t))],
                "distance_samples": [{"t": i, "value": 700 + i * d / t} for i in range(int(t))]},
            "hr_samples": [{"t": i, "bpm": 150 + i % 10} for i in range(int(t))]}


class RunMetricsTests(unittest.IsolatedAsyncioTestCase):
    async def round_trip(self, metrics, source):
        """Exercise the real sync statement, serialized storage value, API and MCP.

        Like test_run_webhook, database I/O is stubbed; serialization is real.
        """
        user = SimpleNamespace(id=uuid.uuid4(), email="runner@example.com", display_name="Runner", name="Runner")
        run_id = uuid.uuid4()
        request = RunBatchSyncRequest(runs=[{
            "id": str(run_id), "completed_at": datetime.now(timezone.utc).isoformat(),
            "distance_km": 13, "duration_seconds": 4300, "avg_pace_sec_per_km": 4300 / 13,
            "data_source": source, "metrics_json": metrics,
        }])
        stored = {}

        async def execute(statement):
            stored.update(statement.compile().params)
            return SimpleNamespace(scalar_one_or_none=lambda: run_id)

        db = SimpleNamespace(execute=execute, scalar=AsyncMock(), info={})
        with patch.object(runs, "queue_run_webhook"), \
             patch.object(runs, "compute_personal_bests", AsyncMock()), \
             patch.object(runs, "check_challenge_participation", AsyncMock()), \
             patch.object(runs, "check_event_participation", AsyncMock()), \
             patch.object(runs, "log_activity", AsyncMock()), \
             patch.object(runs, "check_achievements_after_sync", AsyncMock(return_value=[])), \
             patch.object(runs.analytics, "capture"):
            response = await runs.sync_runs(request, user, db)
        self.assertEqual(response.synced_count, 1)
        self.assertTrue(stored["metrics_json"])
        # JSONB serializes/deserializes a dictionary, retaining all nested provider fields.
        stored["metrics_json"] = json.loads(json.dumps(stored["metrics_json"]))
        run = Run(**stored)
        detail = await runs.get_run(run_id, user, SimpleNamespace(scalar=AsyncMock(return_value=run)))
        api = detail.model_dump(mode="json")
        for key, value in stored["metrics_json"].items():
            self.assertEqual(api["metrics_json"][key], value)
        row = {column.name: getattr(run, column.name) for column in Run.__table__.columns}

        @asynccontextmanager
        async def connect():
            yield object()

        with patch.object(agent_mcp, "engine", SimpleNamespace(connect=connect)), \
             patch.object(agent_mcp, "_athlete", AsyncMock(return_value={"id": user.id})), \
             patch.object(agent_mcp, "_rows", AsyncMock(side_effect=lambda *_: [copy.deepcopy(row)])):
            coach = json.loads(await agent_mcp.get_run(str(run_id), user.email, full_fidelity=True))
            compact = json.loads(await agent_mcp.get_run(str(run_id), user.email, max_hr_samples=12))
            selected = json.loads(await agent_mcp.get_run(str(run_id), user.email, streams=["hr_samples"]))
        self.assertEqual(coach["metrics"], api["metrics_json"])
        self.assertEqual(compact["segments"], coach["segments"])
        self.assertEqual(selected["step_summary"], coach["step_summary"])
        self.assertNotIn("distance_samples", selected["metrics"])
        webhook = build_payload(run, user, "run.completed")
        self.assertEqual(webhook["data"]["step_summary"], coach["step_summary"])
        self.assertEqual(webhook["data"]["segments"], coach["segments"])
        self.assertEqual(webhook["data"]["full_streams"]["arguments"]["run_id"], str(run_id))
        self.assertLessEqual(len(_encoded(webhook)), PAYLOAD_LIMIT)
        return coach, compact

    async def test_treadmill_cruise_intervals(self):
        original = treadmill_metrics()
        coach, compact = await self.round_trip(original, "bluetooth_ftms")
        self.assertEqual(len(coach["segments"]), 7)
        rep = coach["step_summary"][1]
        self.assertEqual(rep["planned"]["pace_min_sec_per_km"], 300)
        self.assertAlmostEqual(rep["actual"]["avg_pace_sec_per_km"], 302)
        self.assertAlmostEqual(rep["actual"]["avg_speed_kmh"], 3600 / 302)
        self.assertEqual(rep["actual"]["max_heart_rate"], 159)
        self.assertEqual(rep["actual"]["avg_incline_percent"], 1.5)
        self.assertEqual(rep["deviation"], {"distance_m": 0, "pace_sec_per_km": 0})
        for stream in ("distance_samples", "reported_speed_samples", "reported_incline_samples"):
            self.assertEqual(len(compact["metrics"]["treadmill"][stream]), 12)
        self.assertEqual(len(compact["metrics"]["hr_samples"]), 12)
        self.assertEqual(compact["hr_sample_count"], len(original["hr_samples"]))
        self.assertEqual(len(coach["metrics"]["hr_samples"]), len(original["hr_samples"]))

    async def test_outdoor_gps(self):
        metrics = {
            "route_points": [{"latitude": 49 + i / 10000, "longitude": -123, "altitude": i,
                              "timestamp": i, "speed": 3} for i in range(300)],
            "elevation_profile": [{"t": i, "elevation_m": i} for i in range(300)],
            "pace_samples": [{"t": i, "value": 333} for i in range(300)],
            "cadence_samples": [{"t": i, "value": 170} for i in range(300)],
            "power_samples": [{"t": i, "value": 250} for i in range(300)],
            "hr_samples": [{"t": i, "bpm": 145} for i in range(300)],
        }
        coach, compact = await self.round_trip(metrics, "gps")
        self.assertEqual(coach["metrics"]["cadence_samples"][0]["value"], 170)
        self.assertEqual(len(coach["route_points"]), 300)
        self.assertEqual(len(compact["route_points"]), 12)
        self.assertEqual(coach["segments"][0]["type"], "lap")

    def test_legacy_and_deviation(self):
        self.assertEqual(normalize_metrics(None), {})
        legacy = normalize_metrics({}, '[{"t":0,"bpm":120}]',
                                   '[{"kilometer":1,"time":"5:00","pace":"5:00"}]', 1.5, 470)
        self.assertEqual(len(legacy["segments"]), 2)
        self.assertEqual(legacy["segments"][1]["status"], "partial")
        self.assertEqual(legacy["segments"][0]["actual"]["avg_heart_rate"], 120)
        self.assertIsNone(legacy["segments"][1]["actual"]["avg_heart_rate"])
        metrics = treadmill_metrics()
        metrics["segments"][1]["planned"]["pace_max_sec_per_km"] = 301
        self.assertEqual(normalize_metrics(metrics)["segments"][1]["deviation"]["pace_sec_per_km"], 1)
        metrics["segments"].append({"step_index": 7, "type": "rep", "status": "not_started"})
        self.assertNotIn("actual", normalize_metrics(metrics)["segments"][-1])

    async def test_run_detail_is_owner_scoped(self):
        db = SimpleNamespace(scalar=AsyncMock(return_value=None))
        user = SimpleNamespace(id=uuid.uuid4())
        with self.assertRaisesRegex(Exception, "404"):
            await runs.get_run(uuid.uuid4(), user, db)
        self.assertIn("runs.user_id", str(db.scalar.await_args.args[0]))
