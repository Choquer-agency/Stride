"""Backfill reported checkmarks and revise remaining pace guides; --apply publishes."""
import argparse
import asyncio
import json
import math
import re
import sys
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT / ".env")
from sqlalchemy import select
from app.database import async_session
from app.models.user import User  # register foreign-key metadata
from app.models.training_plan import TrainingPlanRecord
from app.services.plan_store import save_plan

MICHELLE = UUID("b5707d78-3539-4f2e-8348-a7b4814afc39")
NOTE = "October 18: reported completions through week 5; shorter runs 7:45–8:15/km, long runs 8:15–8:45/km. Week 5 long run remains open."
PROGRESS = """COACH-CONFIRMED PROGRESS — reported October 18, 2026
Coach-confirmed week 1: all runs and Peloton Strength completed.
Coach-confirmed week 2: all runs and Peloton Strength completed.
Coach-confirmed week 3: all runs completed.
Coach-confirmed week 4: all runs completed.
Coach-confirmed week 5: shorter runs and Peloton Strength completed.
Peloton Strength was not completed in weeks 3–4. Week 5's long run is still pending. Exact completion days and individual finish times were not supplied; these are completion checkmarks, not estimated run results.
"""


def revise(content):
    if PROGRESS in content:
        return content
    before, *blocks = re.split(r"(?=^WEEK \d+)", content, flags=re.M)
    before = re.sub(r"Pace guides are rough and ease slightly as you get fitter; conversational effort always wins over the number\.",
        "From week 5, shorter runs use a 7:45–8:15/km guide and long runs 8:15–8:45/km. These are easy-effort guides, not required speeds; comfortable conversation takes priority, and slowing down is welcome. No automatic pace increases are prescribed.", before)
    before = re.sub(r"Easy Run: [^\n]+", "Easy Run: from week 5, 7:45–8:15/km — relaxed, conversational effort; slower is welcome. Recent 7:30/km shorter runs may have been too fast for easy effort.", before)
    before = re.sub(r"Long Run: [^\n]+", "Long Run: from week 5, 8:15–8:45/km — start at the slower end and keep the effort comfortable. Slow further when needed.", before)
    updated = [before.rstrip() + "\n\n" + PROGRESS + "\n"]
    for block in blocks:
        number = int(re.match(r"WEEK (\d+)", block)[1])
        if number == 1:
            # Her reported class was absent from the original first-week prescription.
            block = block.replace("- Saturday: Rest", "- Saturday: Peloton Strength – 20–30 min class. Coach-confirmed completed this week; suggested calendar placement only, exact day not reported.", 1)
        if number >= 5:
            lines = []
            for line in block.splitlines():
                runnable = re.match(r"- \w+: (?:Run|Long Run|Race Day)\b", line)
                if runnable:
                    long = ": Long Run" in line or ": Race Day" in line
                    pace = "8:15–8:45" if long else "7:45–8:15"
                    line = re.sub(r"\d{1,2}:\d{2}–\d{1,2}:\d{2}/km", pace + "/km", line)
                    distance = re.search(r"Total:\s*([\d.]+)\s*km", line)
                    if distance and ": Race Day" not in line:
                        estimate = math.floor(float(distance[1]) * (8.5 if long else 8) + 0.5)
                        line = re.sub(r"– \d+ min:", f"– {estimate} min:", line, count=1)
                lines.append(line)
            block = "\n".join(lines) + "\n\n"
        updated.append(block)
    result = "".join(updated).rstrip() + "\n"
    result = result.replace("After this, 21.1 km on fresh, tapered legs is a formality.", "Recover well after this peak run and begin the taper; race-day effort stays comfortable.")
    assert len(re.findall(r"^WEEK \d+", result, re.M)) == 18
    assert result.count("Coach-confirmed week") == 5
    return result


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    async with async_session() as db:
        record = (await db.execute(select(TrainingPlanRecord).where(
            TrainingPlanRecord.user_id == MICHELLE, TrainingPlanRecord.is_active.is_(True)
        ).with_for_update())).scalar_one()
        content = revise(record.raw_plan_content)
        if content == record.raw_plan_content:
            print("Already applied; no new version created.")
            return
        profile = dict(record.athlete_profile or {})
        profile["recent_runs"] = (profile.get("recent_runs", "") + "\nOctober 18 update: all runs completed in weeks 1–4; week 5 shorter runs done, long run pending. Peloton done weeks 1, 2 and 5, omitted weeks 3 and 4. Recent shorter pace about 7:30/km felt possibly too fast; longer runs 8:15–8:45/km.")
        profile["training_notes"] = profile.get("training_notes", "") + "\nCurrent pace guides from week 5: shorter runs 7:45–8:15/km; long runs 8:15–8:45/km. Keep effort conversational; slow down when needed. Preserve distance progression and flexible scheduling. No automatic faster targets or race finish-time goal. Completion-only checkmarks are recorded in the plan's coach-confirmed progress section; exact session times/days were not supplied."
        profile["reported_completion_weeks"] = {"1": {"runs": "all", "peloton": True}, "2": {"runs": "all", "peloton": True}, "3": {"runs": "all", "peloton": False}, "4": {"runs": "all", "peloton": False}, "5": {"runs": "shorter_only", "peloton": True}}
        preview = ROOT / "output/michelle-plan-update"
        preview.mkdir(parents=True, exist_ok=True)
        (preview / "plan.txt").write_text(content)
        (preview / "athlete_profile.json").write_text(json.dumps(profile, indent=2) + "\n")
        print("Prepared 18 weeks: 14 completed runs, 3 Peloton checkmarks; week 5 long run open.")
        if not args.apply:
            print("Preview only: output/michelle-plan-update/plan.txt")
            return
        new = await save_plan(db, MICHELLE, content, source="server_edit",
            race_type=record.race_type, race_date=record.race_date, race_name=record.race_name,
            goal_time=record.goal_time, custom_distance_km=record.custom_distance_km,
            start_date=record.start_date, fitness_level=record.fitness_level,
            client_plan_id=record.client_plan_id, change_note=NOTE, athlete_profile=profile)
        await db.commit()
        (Path(__file__).parent / "plan.txt").write_text(content)
        (Path(__file__).parent / "athlete_profile.json").write_text(json.dumps(profile, indent=2) + "\n")
        print(f"Published active plan {new.id}; previous version retained. Existing run records unchanged.")


if __name__ == "__main__":
    asyncio.run(main())
