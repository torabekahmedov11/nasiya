import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from database.database import SessionLocal
from database.models import Store, Debt, Tariff, ActionLog
from services.eskiz import send_sms

def check_overdue_and_send_sms():
    logging.info("Running daily scheduled job: check overdue debts and send SMS.")
    now = datetime.utcnow()
    
    with SessionLocal() as session:
        # Faqat muddati o'tganlarni olamiz
        overdue_debts = session.query(Debt).filter(Debt.deadline < now, Debt.status == 'active').all()
        
        for debt in overdue_debts:
            db_store = session.query(Store).get(debt.store_id)
            if not db_store: continue
            
            tariff = session.query(Tariff).get(db_store.tariff_id) if db_store.tariff_id else None
            if not tariff or db_store.sms_used_this_month >= tariff.sms_limit:
                continue # SMS limiti qolmagan yoki tarifi yo'q
                
            # Kunlik bitta jo'natilganmi yo'qmi tekshirish tavsiya etiladi.
            # Hozircha oddiy qilib jo'natamiz.
            msg = f"Sizning {db_store.store_name} do'konida {debt.amount} so'm qarzingiz bor. Muddati tugagan. Iltimos to'lang. Batafsil: @NasiyaDaftariBot" if db_store.locale == 'uz_lat' else f"Сизнинг {db_store.store_name} дўконида {debt.amount} сўм қарзингиз бор. Муддати тугаган. Илтимос тўланг. Батафсил: @NasiyaDaftariBot"
            
            if send_sms(debt.client_phone, msg):
                db_store.sms_used_this_month += 1
                log = ActionLog(store_id=db_store.id, user_id=db_store.owner_id, action_type="auto_sms", description=f"Auto SMS to {debt.client_name}")
                session.add(log)
                
        session.commit()

def setup_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    # Schedule every day at 09:00
    scheduler.add_job(check_overdue_and_send_sms, 'cron', hour=9, minute=0)
    
    return scheduler
