"""Add provisional training pace ranges to Carson's active plan, preserving its history."""
import asyncio
import copy
import json
import re
import sys
from pathlib import Path
from uuid import UUID
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sqlalchemy import select
from app.database import async_session, engine
from app.models.user import User
from app.services import plan_store

async def main():
    here = Path(__file__).parent
    uid = UUID('825f9687-6ad2-4d4d-b3f0-06ec974e8dba')
    try:
        async with async_session() as db:
            user = (await db.execute(select(User).where(User.id == uid).with_for_update())).scalar_one()
            assert user.name == 'Carson Heppell'
            old = await plan_store.get_active(db, uid)
            assert old is not None
            if (old.athlete_profile or {}).get('pace_guidance'):
                raise RuntimeError('Pace guidance already present; review rather than replace')
            content = old.raw_plan_content
            content = content.replace('No fixed pace targets or speedwork initially.', 'Provisional starting guides: easy runs 6:10–6:50/km, long runs 6:20–7:00/km, optional recovery runs 6:30–7:10/km. These are conservative coaching estimates from the reported easy 8 km, not a fitness-test result. Conversational effort overrides the range: slow down or walk for hills, heat or fatigue. Review after the first two outings; do not force these paces. No speedwork initially.')
            content, easy_count = re.subn(r'(Easy Run — Total: [\d.]+ km)\.', r'\1 at 6:10–6:50/km.', content)
            content, long_count = re.subn(r'(Long Run — Total: [\d.]+ km)\.', r'\1 at 6:20–7:00/km.', content)
            content = re.sub(r'(Optional third outing: \d+ km) very easy', r'\1 at 6:30–7:10/km, very easy', content)
            assert easy_count == 17 and long_count == 24, (easy_count, long_count)
            profile = copy.deepcopy(old.athlete_profile or {})
            profile['pace_guidance'] = dict(easy='6:10–6:50/km',long='6:20–7:00/km',optional_recovery='6:30–7:10/km',status='Provisional coaching estimates; conversational effort overrides. Review after two outings.',race='No race pace prescribed before readiness review; sub-4 and 3:45 remain aspirations.')
            record = await plan_store.save_plan(db, uid, content, source='server_edit',
                race_type=old.race_type, race_date=old.race_date, race_name=old.race_name,
                goal_time=old.goal_time, start_date=old.start_date, fitness_level=old.fitness_level,
                custom_distance_km=old.custom_distance_km, client_plan_id=old.client_plan_id,
                athlete_profile=profile, change_note='Added starting pace guides: easy 6:10–6:50/km; long 6:20–7:00/km; optional recovery 6:30–7:10/km. Stay conversational; slower is fine. Flexible schedule unchanged.')
            await db.commit()
            (here / 'plan.txt').write_text(content)
            (here / 'athlete_profile.json').write_text(json.dumps(profile,indent=2)+'\n')
            schedule = json.loads((here / 'weekly_schedule.json').read_text())
            for week in schedule:
                week['easy_pace'] = profile['pace_guidance']['easy'] if week['easy_km'] else None
                week['long_pace'] = profile['pace_guidance']['long'] if week['week'] != 25 else None
                week['optional_pace'] = profile['pace_guidance']['optional_recovery'] if week['optional_km'] else None
                week['notes'] = re.sub(r'(Optional third outing: \d+ km) very easy', r'\1 at 6:30–7:10/km, very easy', week['notes'])
            (here / 'weekly_schedule.json').write_text(json.dumps(schedule,indent=2)+'\n')
            print(f'Saved {record.id}: numeric paces on {easy_count} easy and {long_count} long-run cards. Previous version retained.')
    finally:
        await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())
