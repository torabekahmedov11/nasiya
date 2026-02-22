import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from database.database import SessionLocal
from database.models import Store, Debt
from services.eskiz import eskiz_gateway

def check_overdue_and_send_sms():
    logging.info("Running daily scheduled job: check overdue debts and send SMS.")
    now = datetime.utcnow()
    
    with SessionLocal() as session:
        overdue_debts = session.query(Debt).filter(Debt.deadline < now, Debt.status == 'active').all()
        
        for debt in overdue_debts:
            store = session.query(Store).filter_by(id=debt.store_id).first()
            if not store: continue
            
            msg = f"Hurmatli {debt.client_name}, sizning {store.store_name} dagi qarzingiz ({debt.amount}) to'lash muddati keldi." if store.locale == 'uz_lat' else f"Ҳурматли {debt.client_name}, сизнинг {store.store_name} даги қарзингиз ({debt.amount}) тўлаш муддати келди."
            
            eskiz_gateway.send_sms(debt.client_phone, msg)

def setup_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    # Schedule every day at 09:00
    scheduler.add_job(check_overdue_and_send_sms, 'cron', hour=9, minute=0)
    
    return scheduler
