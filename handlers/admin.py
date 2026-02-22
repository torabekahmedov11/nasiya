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
        InlineKeyboardButton("📢 Xabar Yuborish", callback_data="admin_broadcast")
    )
    markup.add(
        InlineKeyboardButton("⚙️ Tariflarni Boshqarish", callback_data="admin_tariffs"),
        InlineKeyboardButton("🏪 Do'konlarni Boshqarish", callback_data="admin_stores")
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

    @bot.callback_query_handler(func=lambda call: call.data == "admin_stores")
    def show_stores_list(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        
        with SessionLocal() as session:
            stores = session.query(Store).all()
            if not stores:
                bot.answer_callback_query(callback.id, "Do'konlar yo'q.", show_alert=True)
                return
                
            text = "🏪 <b>Do'konlar Ro'yxati:</b>\n"
            markup = InlineKeyboardMarkup()
            for s in stores:
                status = "🔴" if not s.is_active else "🟢"
                markup.add(InlineKeyboardButton(f"{status} {s.store_name} ({s.owner_phone})", callback_data=f"admin_store_{s.id}"))
                
            markup.add(InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back"))
            bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id, parse_mode="HTML", reply_markup=markup)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("admin_store_") and len(call.data.split('_')) == 3)
    def store_details(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        store_id = int(callback.data.split('_')[2])
        
        with SessionLocal() as session:
            store = session.query(Store).get(store_id)
            if not store: return
            
            tariff = session.query(Tariff).get(store.tariff_id) if store.tariff_id else None
            tariff_name = tariff.name if tariff else "Yo'q"
            sub_end = store.subscription_end_date.strftime("%Y-%m-%d") if store.subscription_end_date else "Cheksiz"
            
            text = (
                f"🏪 Do'kon: <b>{store.store_name}</b>\n"
                f"👤 Egasi: {store.owner_phone}\n"
                f"📦 Tarif: {tariff_name}\n"
                f"⏳ Obuna tugaydi: {sub_end}\n"
                f"📨 SMS ishlatilgan: {store.sms_used_this_month}\n"
                f"Holati: {'🟢 Faol' if store.is_active else '🔴 Bloklangan'}"
            )
            
            markup = InlineKeyboardMarkup()
            if store.is_active:
                markup.add(InlineKeyboardButton("🔴 Bloklash", callback_data=f"admin_sblock_{store.id}"))
            else:
                markup.add(InlineKeyboardButton("🟢 Qulfni ochish", callback_data=f"admin_sunblock_{store.id}"))
                
            markup.add(
                InlineKeyboardButton("➕ SMS qo'shish", callback_data=f"admin_ssms_{store.id}"),
                InlineKeyboardButton("⏳ Obuna qo'shish", callback_data=f"admin_ssub_{store.id}")
            )
            markup.add(InlineKeyboardButton("🔙 Do'konlar ro'yxatiga", callback_data="admin_stores"))
            
            bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id, parse_mode="HTML", reply_markup=markup)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("admin_sblock_") or call.data.startswith("admin_sunblock_"))
    def toggle_store_status(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        data = callback.data.split('_')
        action = data[1]
        store_id = int(data[2])
        
        with SessionLocal() as session:
            store = session.query(Store).get(store_id)
            if store:
                store.is_active = (action == "sunblock")
                session.commit()
                bot.answer_callback_query(callback.id, "Holat o'zgartirildi!", show_alert=True)
                
        # Refresh details
        callback.data = f"admin_store_{store_id}"
        store_details(callback)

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

    class AdminStoreSmsState(StatesGroup):
        waiting_for_amount = State()

    class AdminStoreSubState(StatesGroup):
        waiting_for_months = State()

    @bot.callback_query_handler(func=lambda call: call.data.startswith("admin_ssms_"))
    def admin_store_sms_prompt(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        store_id = int(callback.data.split('_')[2])
        
        bot.set_state(callback.from_user.id, AdminStoreSmsState.waiting_for_amount, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['store_id'] = store_id
            
        bot.send_message(callback.message.chat.id, "Qo'shmoqchi bo'lgan SMS limitni miqdorini yozing (- manfiy yozib limitni kamaytirishingiz ham mumkin):")

    @bot.message_handler(state=AdminStoreSmsState.waiting_for_amount)
    def admin_store_sms_process(message: Message):
        if message.from_user.id != ADMIN_ID: return
        try:
            amount = int(message.text)
        except:
            bot.send_message(message.chat.id, "Faqat butun son kiriting.")
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            store_id = data.get('store_id')
            
        with SessionLocal() as session:
            store = session.query(Store).get(store_id)
            if store:
                store.sms_used_this_month -= amount # Ayirsak limit ko'payadi
                session.commit()
                bot.send_message(message.chat.id, f"✅ Do'konga {amount} ta SMS limit qo'shildi (yoki ayirildi).", reply_markup=get_admin_keyboard())
                
        bot.delete_state(message.from_user.id, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("admin_ssub_"))
    def admin_store_sub_prompt(callback: CallbackQuery):
        if callback.from_user.id != ADMIN_ID: return
        store_id = int(callback.data.split('_')[2])
        
        bot.set_state(callback.from_user.id, AdminStoreSubState.waiting_for_months, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['store_id'] = store_id
            
        bot.send_message(callback.message.chat.id, "Necha oylik obuna qo'shmoqchisiz (faqat raqamda):")

    @bot.message_handler(state=AdminStoreSubState.waiting_for_months)
    def admin_store_sub_process(message: Message):
        from datetime import timedelta
        if message.from_user.id != ADMIN_ID: return
        try:
            months = int(message.text)
        except:
            bot.send_message(message.chat.id, "Faqat butun son kiriting.")
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            store_id = data.get('store_id')
            
        with SessionLocal() as session:
            store = session.query(Store).get(store_id)
            if store:
                from datetime import datetime
                now = datetime.utcnow()
                if not store.subscription_end_date or store.subscription_end_date < now:
                    base_date = now
                else:
                    base_date = store.subscription_end_date
                    
                store.subscription_end_date = base_date + timedelta(days=30*months)
                session.commit()
                bot.send_message(message.chat.id, f"✅ Do'konga {months} oylik obuna qo'shildi.", reply_markup=get_admin_keyboard())
                
        bot.delete_state(message.from_user.id, message.chat.id)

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
