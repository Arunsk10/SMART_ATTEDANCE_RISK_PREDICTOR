import asyncio
from sqlalchemy import inspect
from app.db.session import engine

async def check():
    insp = inspect(engine.sync_engine)
    print('Tables:', [t for t in insp.get_table_names() if 'medical' in t.lower()])
    
    cols = [c['name'] for c in insp.get_columns('medical_leaves')]
    print('medical_leaves columns:', cols)
    
    for c in inspect(engine.sync_engine).get_columns('attendance_records'):
        if c['name'] == 'status':
            print(f'status column type: {c["type"]}')

asyncio.run(check())