import io
import csv
from datetime import datetime
from telebot import TeleBot
from telebot.types import Message, InputFile

from database.database import SessionLocal
from database.models import Store, Debt, Tariff
from handlers.debts import get_user_store

def register_handlers(bot: TeleBot):
    
    @bot.message_handler(func=lambda msg: msg.text in ["📊 Hisobotlar (CSV)", "📊 Ҳисоботлар (CSV)"])
    def generate_csv_report(message: Message):
        store, role = get_user_store(message.from_user.id)
        if not store or role != "owner":
            return
            
        with SessionLocal() as session:
            db_store = session.query(Store).get(store.id)
            tariff = session.query(Tariff).get(db_store.tariff_id) if db_store.tariff_id else None
            
            if not tariff or tariff.name != 'premium':
                text = "❌ CSV hisobot faqat Premium tarifida mavjud. Obuna menyusidan tarifingizni yangilang." if store.locale == 'uz_lat' else "❌ CSV ҳисобот фақат Премиум таърифида мавжуд. Обуна менюсидан таърифингизни янгиланг."
                bot.send_message(message.chat.id, text)
                return
                
            bot.send_message(message.chat.id, "Hisobot tayyorlanmoqda..." if store.locale == 'uz_lat' else "Ҳисобот тайёрланмоқда...")
            debts = session.query(Debt).filter_by(store_id=store.id).all()
            
        if not debts:
            text = "Qarzlar mavjud emas." if store.locale == 'uz_lat' else "Қарзлар мавжуд эмас."
            bot.send_message(message.chat.id, text)
            return
            
        output = io.StringIO(newline='')
        writer = csv.writer(output)
        
        headers = [
            "Mijoz Ismi" if store.locale == 'uz_lat' else "Мижоз Исми",
            "Telefon",
            "Summa",
            "Izoh",
            "Qo'shilgan sana" if store.locale == 'uz_lat' else "Қўшилган сана",
            "Muddat",
            "Holat" if store.locale == 'uz_lat' else "Ҳолат"
        ]
        writer.writerow(headers)
        
        for d in debts:
            writer.writerow([
                d.client_name,
                d.client_phone,
                d.amount,
                d.description,
                d.created_at.strftime("%Y-%m-%d"),
                d.deadline.strftime("%Y-%m-%d"),
                "To'langan" if d.status == 'paid' else "Faol"
            ])
            
        output.seek(0)
        
        file_name = f"Hisobot_{store.store_name}_{datetime.now().strftime('%Y%m%d')}.csv"
        # PyTelegramBotAPI uses InputFile directly from BytesIO or reading file
        bio = io.BytesIO(output.getvalue().encode('utf-8-sig'))
        bio.name = file_name
        
        caption = "Sizning hisobotingiz tayyor (CSV formatida)." if store.locale == 'uz_lat' else "Сизнинг ҳисоботингиз тайёр (CSV форматида)."
        bot.send_document(message.chat.id, bio, caption=caption)
