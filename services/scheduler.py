import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from database.database import AsyncSessionLocal
from database.models import Store, Debt
from services.eskiz import eskiz_gateway

async def check_overdue_and_send_sms():
    logging.info("Running daily scheduled job: check overdue debts and send SMS.")
    now = datetime.utcnow()
    
    async with AsyncSessionLocal() as session:
        query = select(Debt).filter(Debt.deadline < now, Debt.status == 'active')
        result = await session.execute(query)
        overdue_debts = result.scalars().all()
        
        for debt in overdue_debts:
            # We also need to get the store to know if it has limits or locale
            store_res = await session.execute(select(Store).filter_by(id=debt.store_id))
            store = store_res.scalar_one_or_none()
            if not store: continue
            
            # Simple message
            msg = f"Hurmatli {debt.client_name}, sizning {store.store_name} dagi qarzingiz ({debt.amount}) to'lash muddati keldi." if store.locale == 'uz_lat' else f"Ҳурматли {debt.client_name}, сизнинг {store.store_name} даги қарзингиз ({debt.amount}) тўлаш муддати келди."
            
            # Send SMS
            eskiz_gateway.send_sms(debt.client_phone, msg)

def setup_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    # Schedule every day at 09:00
    scheduler.add_job(check_overdue_and_send_sms, 'cron', hour=9, minute=0)
    
    # Also for testing, we can add an interval run
    # scheduler.add_job(check_overdue_and_send_sms, 'interval', minutes=5)
    
    return scheduler
