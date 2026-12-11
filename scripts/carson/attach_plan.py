"""Attach Carson's first plan to his verified UUID; refuse to replace an existing plan."""
import asyncio
import json
import sys
from datetime import date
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
    profile = json.loads((here / 'athlete_profile.json').read_text())
    uid = UUID(profile['account_id'])
    try:
        async with async_session() as db:
            user = (await db.execute(select(User).where(User.id == uid).with_for_update())).scalar_one()
            if user.name != 'Carson Heppell':
                raise RuntimeError('Account identity changed; review before writing')
            if await plan_store.get_active(db, uid):
                raise RuntimeError('Account already has an active plan; review rather than replace')
            record = await plan_store.save_plan(db, uid, (here / 'plan.txt').read_text(), source='server_edit',
                race_type='Marathon', race_date=date.fromisoformat(profile['race_date']),
                race_name=profile['race_name'], goal_time=None,
                start_date=date.fromisoformat(profile['start_date']), fitness_level='beginner',
                athlete_profile=profile,
                change_note='Your flexible Maui Marathon plan: one weekly run through Christmas, then two core runs and optional third. No scheduled strength. Race April 25, 2027; time goals reassessed with training.')
            user.current_race_type = 'Marathon'
            await db.commit()
            print(f'Saved plan {record.id} for {user.name}; flexible_schedule=True; race={record.race_date}')
    finally:
        await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())
