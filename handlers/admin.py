from telebot import TeleBot
from telebot.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from telebot.handler_backends import State, StatesGroup
from sqlalchemy import func

from database.database import SessionLocal
from database.models import Store, Debt, Staff, Tariff

ADMIN_ID = 1059197464

class AdminBroadcastState(StatesGroup):
    waiting_for_message = State()

class AdminTariffState(StatesGroup):
    waiting_for_price = State()

def get_admin_keyboard():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📊 Statistika", callback_data="admin_stats"),
        InlineKeyboardButton("📢 Xabar Yuborish", callback_data="admin_broadcast"),
        InlineKeyboardButton("⚙️ Tariflarni Boshqarish", callback_data="admin_tariffs")
    )
    return markup

def register_handlers(bot: TeleBot):
    
    @bot.message_handler(commands=['admin'])
    def cmd_admin(message: Message):
        if message.from_user.id != ADMIN_ID:
            return
            
        bot.send_message(message.chat.id, "👨‍💻 <b>Admin Panelga xush kelibsiz!</b>", reply_markup=get_admin_keyboard(), parse_mode="HTML")

    @bot.callback_query_handler(func=lambda call: call.data == "admin_stats")
    def show_stats(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        
        with SessionLocal() as session:
            stores_count = session.query(Store).count()
            staff_count = session.query(Staff).count()
            active_debts_count = session.query(Debt).filter_by(status='active').count()
            total_money = session.query(func.sum(Debt.amount)).filter_by(status='active').scalar() or 0
            
            text = (
                f"📊 <b>Umumiy Statistika</b>:\n\n"
                f"🏢 Do'konlar: {stores_count}\n"
                f"👥 Xodimlar: {staff_count}\n"
                f"📝 Faol qarzlar: {active_debts_count} ta\n"
                f"💰 Jami aylanmadagi summa: {total_money:,.0f} so'm\n"
            )
            
            bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id, parse_mode="HTML", reply_markup=get_admin_keyboard())

    @bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast")
    def broadcast_prompt(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        
        bot.send_message(callback.message.chat.id, "📢 Yubormoqchi bo'lgan xabaringizni matnini yozing:")
        bot.set_state(callback.from_user.id, AdminBroadcastState.waiting_for_message, callback.message.chat.id)

    @bot.message_handler(state=AdminBroadcastState.waiting_for_message)
    def process_broadcast(message: Message):
        if message.from_user.id != ADMIN_ID: return
        
        text = message.text
        sent = 0
        with SessionLocal() as session:
            stores = session.query(Store).all()
            for store in stores:
                try:
                    bot.send_message(store.owner_id, text)
                    sent += 1
                except:
                    pass
                    
        bot.delete_state(message.from_user.id, message.chat.id)
        bot.send_message(message.chat.id, f"✅ Xabar {sent} ta do'konga muvaffaqiyatli yuborildi.", reply_markup=get_admin_keyboard())

    @bot.callback_query_handler(func=lambda call: call.data == "admin_tariffs")
    def show_tariffs(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        
        with SessionLocal() as session:
            tariffs = session.query(Tariff).all()
            
            text = "⚙️ <b>Tariflar:</b>\n\n"
            markup = InlineKeyboardMarkup()
            for t in tariffs:
                text += f"🔹 <b>{t.name.upper()}</b> - {t.price:,.0f} so'm (SMS: {t.sms_limit}, Xodimlar: {t.staff_limit})\n"
                markup.add(InlineKeyboardButton(f"✏️ {t.name.upper()} narxini tahrirlash", callback_data=f"edit_tarif_{t.id}"))
                
            markup.add(InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back"))
            
            bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id, parse_mode="HTML", reply_markup=markup)

    @bot.callback_query_handler(func=lambda call: call.data == "admin_back")
    def admin_back(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        bot.edit_message_text("👨‍💻 <b>Admin Panelga xush kelibsiz!</b>", callback.message.chat.id, callback.message.message_id, reply_markup=get_admin_keyboard(), parse_mode="HTML")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_tarif_"))
    def edit_tariff_prompt(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        
        tariff_id = int(callback.data.split('_')[2])
        bot.set_state(callback.from_user.id, AdminTariffState.waiting_for_price, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['edit_tariff_id'] = tariff_id
            
        bot.send_message(callback.message.chat.id, f"Tarif uchun yangi narxni kiriting (raqamda):")

    @bot.message_handler(state=AdminTariffState.waiting_for_price)
    def process_tariff_price(message: Message):
        if message.from_user.id != ADMIN_ID: return
        
        try:
            price = float(message.text)
        except:
            bot.send_message(message.chat.id, "❌ Faqat raqam kiriting!")
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            tariff_id = data.get('edit_tariff_id')
            
        with SessionLocal() as session:
            tariff = session.query(Tariff).get(tariff_id)
            if tariff:
                tariff.price = price
                session.commit()
                
        bot.delete_state(message.from_user.id, message.chat.id)
        bot.send_message(message.chat.id, "✅ Narx muvaffaqiyatli o'zgartirildi.", reply_markup=get_admin_keyboard())
