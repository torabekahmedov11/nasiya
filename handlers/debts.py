import math
from datetime import datetime
from telebot import TeleBot
from telebot.types import Message, CallbackQuery
from telebot.handler_backends import State, StatesGroup

from database.database import SessionLocal
from database.models import Store, Staff, Debt, Payment, ActionLog
from keyboards.inline import get_calendar_keyboard, get_pagination_keyboard, get_debt_action_keyboard
from keyboards.reply import get_cancel_keyboard, get_main_keyboard

class AddDebtState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_amount = State()
    waiting_for_desc = State()
    waiting_for_deadline = State()

class PayDebtState(StatesGroup):
    waiting_for_amount = State()

class SearchState(StatesGroup):
    waiting_for_term = State()

class EditDebtState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_amount = State()
    waiting_for_deadline = State()

def get_user_store(user_id: int):
    with SessionLocal() as session:
        store = session.query(Store).filter_by(owner_id=user_id).first()
        if store: return store, "owner"
        
        staff = session.query(Staff).filter_by(user_id=user_id, is_active=True).first()
        if staff:
            store = session.query(Store).filter_by(id=staff.store_id).first()
            return store, "staff"
    return None, None

def show_debts_page(bot: TeleBot, chat_id: int, store_id: int, page: int = 1, search_term: str = None, locale: str = 'uz_lat', edit_msg_id: int = None):
    ITEMS_PER_PAGE = 20
    offset = (page - 1) * ITEMS_PER_PAGE
    
    with SessionLocal() as session:
        query = session.query(Debt).filter_by(store_id=store_id, status='active')
        if search_term:
            query = query.filter(Debt.client_name.ilike(f"%{search_term}%"))
            
        total_items = query.count()
        total_pages = math.ceil(total_items / ITEMS_PER_PAGE) if total_items > 0 else 1
        
        items = query.order_by(Debt.deadline.asc()).offset(offset).limit(ITEMS_PER_PAGE).all()
        
        if not items:
            text = "Qarzlar topilmadi." if locale == 'uz_lat' else "Қарзлар топилмади."
            if edit_msg_id:
                bot.edit_message_text(text, chat_id, edit_msg_id)
            else:
                bot.send_message(chat_id, text)
            return
            
        text = f"📋 Qarzlar ro'yxati (Sahifa {page}/{total_pages}):\n\n" if locale == 'uz_lat' else f"📋 Қарзлар рўйхати (Саҳифа {page}/{total_pages}):\n\n"
        
        now = datetime.utcnow()
        for idx, item in enumerate(items, 1):
            is_overdue = "❌" if item.deadline < now else "⌛"
            text += f"<b>{idx}. {item.client_name}</b> ({item.client_phone})\n"
            text += f"💰 Summa: {item.amount}\n"
            text += f"📅 Muddat: {item.deadline.strftime('%Y-%m-%d')} {is_overdue}\n"
            text += f"📝 Izoh: {item.description}\n"
            text += f"ID: <code>/pay_{item.id}</code> (Boshqarish uchun)\n\n"
            
        markup = get_pagination_keyboard(page, total_pages, search_term)
        if edit_msg_id:
            bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=markup, parse_mode="HTML")
        else:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")

def show_overdue_debts_page(bot: TeleBot, chat_id: int, store_id: int, page: int = 1, locale: str = 'uz_lat', edit_msg_id: int = None):
    ITEMS_PER_PAGE = 20
    offset = (page - 1) * ITEMS_PER_PAGE
    
    with SessionLocal() as session:
        now = datetime.utcnow()
        query = session.query(Debt).filter(Debt.store_id==store_id, Debt.status=='active', Debt.deadline < now)
            
        total_items = query.count()
        total_pages = math.ceil(total_items / ITEMS_PER_PAGE) if total_items > 0 else 1
        
        items = query.order_by(Debt.deadline.asc()).offset(offset).limit(ITEMS_PER_PAGE).all()
        
        if not items:
            text = "Muddat o'tgan qarzlar topilmadi." if locale == 'uz_lat' else "Муддати ўтган қарзлар топилмади."
            if edit_msg_id:
                bot.edit_message_text(text, chat_id, edit_msg_id)
            else:
                bot.send_message(chat_id, text)
            return
            
        text = f"⚠️ Muddat o'tganlar (Sahifa {page}/{total_pages}):\n\n" if locale == 'uz_lat' else f"⚠️ Муддати ўтганлар (Саҳифа {page}/{total_pages}):\n\n"
        
        for idx, item in enumerate(items, 1):
            text += f"<b>{idx}. {item.client_name}</b> ({item.client_phone})\n"
            text += f"💰 Summa: {item.amount}\n"
            text += f"📅 Muddat: {item.deadline.strftime('%Y-%m-%d')} ❌\n"
            text += f"Boshqarish: <code>/pay_{item.id}</code>\n"
            text += f"SMS Yuborish: <code>/sms_{item.id}</code>\n\n"
            
        markup = get_pagination_keyboard(page, total_pages, "overdue", locale)
        if edit_msg_id:
            bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=markup, parse_mode="HTML")
        else:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")

def register_handlers(bot: TeleBot):
    
    @bot.message_handler(func=lambda msg: msg.text in ["➕ Qarz qo'shish", "➕ Қарз қўшиш"])
    def add_debt_start(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        
        bot.set_state(message.from_user.id, AddDebtState.waiting_for_name, message.chat.id)
        text = "Mijoz ismini kiriting:" if store.locale == 'uz_lat' else "Мижоз исмини киритинг:"
        bot.send_message(message.chat.id, text, reply_markup=get_cancel_keyboard(store.locale))

    @bot.message_handler(state=AddDebtState.waiting_for_name)
    def process_debt_name(message: Message):
        store, role = get_user_store(message.from_user.id)
        if not store: return
        
        if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
            bot.delete_state(message.from_user.id, message.chat.id)
            bot.send_message(message.chat.id, "Bekor qilindi" if store.locale == 'uz_lat' else "Бекор қилинди", reply_markup=get_main_keyboard(is_owner=(role == "owner"), locale=store.locale))
            return

        with SessionLocal() as session:
            existing = session.query(Debt).filter_by(store_id=store.id, status='active', client_name=message.text).first()
            if existing:
                text = f"⚠️ Baza ro'yxatida **{message.text}** ismli faol qarz mavjud! Iltimos, boshqa ism kiriting yoki eskini to'lang." if store.locale == 'uz_lat' else f"⚠️ База рўйхатида **{message.text}** иcмли фаол қарз мавжуд! Илтимос, бошқа исм киритинг ёки эскини тўланг."
                bot.send_message(message.chat.id, text)
                return

        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data['client_name'] = message.text
            
        text = "Mijoz telefon raqamini kiriting (masalan: 971234567):" if store.locale == 'uz_lat' else "Мижоз телефон рақамини киритинг (масалан: 971234567):"
        bot.send_message(message.chat.id, text)
        bot.set_state(message.from_user.id, AddDebtState.waiting_for_phone, message.chat.id)

    @bot.message_handler(state=AddDebtState.waiting_for_phone)
    def process_debt_phone(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        
        phone = message.text.replace(' ', '').replace('+', '')
        if phone.startswith('998') and len(phone) == 12:
            phone = '+' + phone
        elif len(phone) == 9 and phone.isdigit():
            phone = '+998' + phone
        else:
            text = "Raqam noto'g'ri. Iltimos 9 xonali (masalan: 971234567) telefon raqam kiriting." if store.locale == 'uz_lat' else "Рақам нотўғри. Илтимос 9 хонали (масалан: 971234567) телефон рақам киритинг."
            bot.send_message(message.chat.id, text)
            return

        with SessionLocal() as session:
            existing = session.query(Debt).filter_by(store_id=store.id, status='active', client_phone=phone).first()
            if existing:
                text = f"⚠️ Baza ro'yxatida **{phone}** raqamli faol qarz mavjud! (Mijoz: {existing.client_name}). Boshqa raqam kiriting." if store.locale == 'uz_lat' else f"⚠️ База рўйхатида **{phone}** рақамли фаол қарз мавжуд! (Мижоз: {existing.client_name}). Бошқа рақам киритинг."
                bot.send_message(message.chat.id, text)
                return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data['client_phone'] = phone
            
        text = "Qarz summasini kiriting (faqat raqam):" if store.locale == 'uz_lat' else "Қарз суммасини киритинг (фақат рақам):"
        bot.send_message(message.chat.id, text)
        bot.set_state(message.from_user.id, AddDebtState.waiting_for_amount, message.chat.id)

    @bot.message_handler(state=AddDebtState.waiting_for_amount)
    def process_debt_amount(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        try:
            amount = float(message.text)
        except ValueError:
            text = "Iltimos, faqat raqam kiriting." if store.locale == 'uz_lat' else "Илтимос, фақат рақам киритинг."
            bot.send_message(message.chat.id, text)
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data['amount'] = amount
            
        from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
        markup = InlineKeyboardMarkup()
        btn_text = "O'tkazib yuborish" if store.locale == 'uz_lat' else "Ўтказиб юбориш"
        markup.add(InlineKeyboardButton(text=btn_text, callback_data="skip_desc"))
        
        text = "Qarz haqida qisqacha izoh kiriting (yoki o'tkazib yuboring):" if store.locale == 'uz_lat' else "Қарз ҳақида қисқача изоҳ киритинг (ёки ўтказиб юборинг):"
        bot.send_message(message.chat.id, text, reply_markup=markup)
        bot.set_state(message.from_user.id, AddDebtState.waiting_for_desc, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data == "skip_desc", state=AddDebtState.waiting_for_desc)
    def skip_debt_desc(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['description'] = ""
            
        bot.delete_message(callback.message.chat.id, callback.message.message_id)
        text = "Qarzni qaytarish muddatini tanlang:" if store.locale == 'uz_lat' else "Қарзни қайтариш муддатини танланг:"
        bot.send_message(callback.message.chat.id, text, reply_markup=get_calendar_keyboard(locale=store.locale))
        bot.set_state(callback.from_user.id, AddDebtState.waiting_for_deadline, callback.message.chat.id)

    @bot.message_handler(state=AddDebtState.waiting_for_desc)
    def process_debt_desc(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data['description'] = message.text
            
        text = "Qarzni qaytarish muddatini tanlang:" if store.locale == 'uz_lat' else "Қарзни қайтариш муддатини танланг:"
        bot.send_message(message.chat.id, text, reply_markup=get_calendar_keyboard(locale=store.locale))
        bot.set_state(message.from_user.id, AddDebtState.waiting_for_deadline, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith('nav_') or call.data.startswith('date_'))
    def process_calendar(callback: CallbackQuery):
        store, role = get_user_store(callback.from_user.id)
        if not store: return
        
        data = callback.data.split('_')
        
        if data[0] == 'nav':
            year, month = int(data[1]), int(data[2])
            bot.edit_message_reply_markup(callback.message.chat.id, callback.message.message_id, reply_markup=get_calendar_keyboard(year, month, store.locale))
            return
            
        if data[0] == 'date':
            date_str = data[1]
            deadline = datetime.strptime(date_str, "%Y-%m-%d")
            
            user_data = {}
            with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as d:
                user_data = d
                
            with SessionLocal() as session:
                new_debt = Debt(
                    store_id=store.id,
                    client_name=user_data['client_name'],
                    client_phone=user_data['client_phone'],
                    amount=user_data['amount'],
                    description=user_data['description'],
                    deadline=deadline
                )
                session.add(new_debt)
                
                log = ActionLog(store_id=store.id, user_id=callback.from_user.id, action_type="add_debt", description=f"Added debt for {user_data['client_name']}")
                session.add(log)
                session.commit()
                
            bot.delete_state(callback.from_user.id, callback.message.chat.id)
            text = "✅ Qarz muvaffaqiyatli saqlandi!" if store.locale == 'uz_lat' else "✅ Қарз муваффақиятли сақланди!"
            bot.delete_message(callback.message.chat.id, callback.message.message_id)
            bot.send_message(callback.message.chat.id, text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))

    @bot.message_handler(func=lambda msg: msg.text in ["📋 Qarzlar ro'yxati", "📋 Қарзлар рўйхати"])
    def list_debts(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        show_debts_page(bot, message.chat.id, store.id, page=1, locale=store.locale)

    @bot.message_handler(func=lambda msg: msg.text in ["⚠️ Muddat o'tganlar", "⚠️ Муддати ўтганлар"])
    def list_overdue(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        show_overdue_debts_page(bot, message.chat.id, store.id, page=1, locale=store.locale)

    @bot.callback_query_handler(func=lambda call: call.data.startswith('page_'))
    def process_pagination(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        _, search_term, page = callback.data.split('_')
        page = int(page)
        
        if search_term == "overdue":
            show_overdue_debts_page(bot, callback.message.chat.id, store.id, page=page, locale=store.locale, edit_msg_id=callback.message.message_id)
        else:
            search = search_term if search_term != "none" else None
            show_debts_page(bot, callback.message.chat.id, store.id, page=page, search_term=search, locale=store.locale, edit_msg_id=callback.message.message_id)

    @bot.message_handler(func=lambda msg: msg.text in ["🔍 Qidirish", "🔍 Қидириш"])
    def search_debts_start(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        
        text = "Mijoz ismining bir qismini kiriting:" if store.locale == 'uz_lat' else "Мижоз исмининг бир қисмини киритинг:"
        bot.send_message(message.chat.id, text, reply_markup=get_cancel_keyboard(store.locale))
        bot.set_state(message.from_user.id, SearchState.waiting_for_term, message.chat.id)

    @bot.message_handler(state=SearchState.waiting_for_term)
    def process_search(message: Message):
        store, role = get_user_store(message.from_user.id)
        
        if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
            bot.delete_state(message.from_user.id, message.chat.id)
            bot.send_message(message.chat.id, "Bekor qilindi" if store.locale == 'uz_lat' else "Бекор қилинди", reply_markup=get_main_keyboard(is_owner=(role == "owner"), locale=store.locale))
            return
            
        bot.delete_state(message.from_user.id, message.chat.id)
        bot.send_message(message.chat.id, "Natijalar:" if store.locale == 'uz_lat' else "Натижалар:", reply_markup=get_main_keyboard(is_owner=(role == "owner"), locale=store.locale))
        show_debts_page(bot, message.chat.id, store.id, page=1, search_term=message.text, locale=store.locale)

    @bot.message_handler(func=lambda msg: msg.text and msg.text.startswith('/pay_'))
    def initiate_payment(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        
        try:
            debt_id = int(message.text.split('_')[1])
        except:
            return
            
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            if not debt or debt.store_id != store.id or debt.status == "paid":
                text = "Qarz topilmadi yoki allaqachon to'langan." if store.locale == 'uz_lat' else "Қарз топилмади ёки аллақачон тўланган."
                bot.send_message(message.chat.id, text)
                return
                
            text = f"Mijoz: {debt.client_name}\nQarz miqdori: {debt.amount}\n\nQanday tahrirlaysiz yoki to'lov qilasiz?" if store.locale == 'uz_lat' else f"Мижоз: {debt.client_name}\nҚарз миқдори: {debt.amount}\n\nҚандай таҳрирлайсиз ёки тўлов қиласиз?"
            bot.send_message(message.chat.id, text, reply_markup=get_debt_action_keyboard(debt.id, store.locale))

    @bot.message_handler(func=lambda msg: msg.text and msg.text.startswith('/sms_'))
    def send_sms_to_client(message: Message):
        from database.models import Tariff
        store, role = get_user_store(message.from_user.id)
        if not store: return
        
        try:
            debt_id = int(message.text.split('_')[1])
        except:
            return
            
        with SessionLocal() as session:
            db_store = session.query(Store).get(store.id)
            tariff = session.query(Tariff).get(db_store.tariff_id) if db_store.tariff_id else None
            
            if not tariff or db_store.sms_used_this_month >= tariff.sms_limit:
                text = "❌ Tarifingiz bo'yicha SMS limitingiz tugagan. Obunangizni yangilang yoki Premium ga o'ting." if store.locale == 'uz_lat' else "❌ Тарифингиз бўйича СМС лимитингиз тугаган."
                bot.send_message(message.chat.id, text)
                return
                
            debt = session.query(Debt).get(debt_id)
            if not debt or debt.store_id != store.id:
                return
                
            # SMS yuborish logikasi (Stub)
            from services.eskiz import send_sms
            is_sent = send_sms(debt.client_phone, f"Hurmatli {debt.client_name}, sizning do'kondan {debt.amount} so'm qarzingiz bor. Iltimos to'lovni amalga oshiring.")
            
            if is_sent:
                db_store.sms_used_this_month += 1
                session.commit()
                text = f"✅ {debt.client_name} raqamiga xabar yuborildi."
            else:
                text = f"⚠️ Xabar yuborishda xatolik yuz berdi. Tugagan bo'lishi mumkin."
                
            bot.send_message(message.chat.id, text)

    @bot.callback_query_handler(func=lambda call: call.data == 'bulk_sms_overdue')
    def process_bulk_sms(callback: CallbackQuery):
        from database.models import Tariff
        from services.eskiz import send_sms
        store, role = get_user_store(callback.from_user.id)
        if not store: return
        
        bot.answer_callback_query(callback.id, "Jo'natilmoqda..." if store.locale == 'uz_lat' else "Жўнатилмоқда...", show_alert=False)
        
        with SessionLocal() as session:
            db_store = session.query(Store).get(store.id)
            tariff = session.query(Tariff).get(db_store.tariff_id) if db_store.tariff_id else None
            
            now = datetime.utcnow()
            overdue_debts = session.query(Debt).filter(Debt.store_id == store.id, Debt.status == 'active', Debt.deadline < now).all()
            
            if not overdue_debts:
                bot.send_message(callback.message.chat.id, "Muddat o'tgan qarzlar yo'q." if store.locale == 'uz_lat' else "Муддати ўтган қарзлар йўқ.")
                return
                
            if not tariff:
                bot.send_message(callback.message.chat.id, "❌ Tarif topilmadi." if store.locale == 'uz_lat' else "❌ Тариф топилмади.")
                return
                
            remaining_sms = tariff.sms_limit - db_store.sms_used_this_month
            if remaining_sms <= 0:
                bot.send_message(callback.message.chat.id, "❌ SMS limit tugagan!" if store.locale == 'uz_lat' else "❌ СМС лимит тугаган!")
                return
                
            sent_count = 0
            for debt in overdue_debts:
                if db_store.sms_used_this_month >= tariff.sms_limit:
                    break
                    
                msg = f"Sizning {store.store_name} do'konida {debt.amount} so'm qarzingiz bor. Iltimos, asabni buzmasdan to'lab qo'ying. @NasiyaDaftariBot orqali ham to'lov qilishingiz mumkin."
                if send_sms(debt.client_phone, msg):
                    db_store.sms_used_this_month += 1
                    sent_count += 1
                    
            session.commit()
            bot.send_message(callback.message.chat.id, f"✅ Jami {len(overdue_debts)} ta qarzdan {sent_count} tasiga SMS yuborildi." if store.locale == 'uz_lat' else f"✅ Жами {len(overdue_debts)} та қарздан {sent_count} тасига СМС юборилди.")

    @bot.callback_query_handler(func=lambda call: call.data.startswith('payfull_'))
    def process_full_payment(callback: CallbackQuery):
        store, role = get_user_store(callback.from_user.id)
        if not store: return
        
        debt_id = int(callback.data.split('_')[1])
        
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            if not debt: return
            
            debt.status = "paid"
            
            payment = Payment(debt_id=debt.id, amount_paid=debt.amount)
            session.add(payment)
            
            log = ActionLog(store_id=store.id, user_id=callback.from_user.id, action_type="pay_full", description=f"Paid full debt {debt.amount} for {debt.client_name}")
            session.add(log)
            session.commit()
            
        text = "✅ Qarz to'liq yopildi." if store.locale == 'uz_lat' else "✅ Қарз тўлиқ ёпилди."
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith('paypart_'))
    def process_part_payment(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        debt_id = int(callback.data.split('_')[1])
        bot.set_state(callback.from_user.id, PayDebtState.waiting_for_amount, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['debt_id'] = debt_id
        
        text = "To'lanayotgan summani kiriting (raqamda):" if store.locale == 'uz_lat' else "Тўланаётган суммани киритинг (рақамда):"
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id)

    @bot.message_handler(state=PayDebtState.waiting_for_amount)
    def process_part_amount(message: Message):
        store, role = get_user_store(message.from_user.id)
        
        try:
            amount_paid = float(message.text)
        except:
            text = "Iltimos faqat raqam kiriting." if store.locale == 'uz_lat' else "Илтимос фақат рақам киритинг."
            bot.send_message(message.chat.id, text)
            return
            
        debt_id = None
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            debt_id = data.get('debt_id')
        
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            
            if amount_paid >= debt.amount:
                debt.status = "paid"
                debt.amount = 0
                text = "✅ Summa qarz miqdoridan ko'p yoki teng bo'lgani uchun qarz to'liq yopildi." if store.locale == 'uz_lat' else "✅ Сумма қарз миқдоридан кўп ёки тенг бўлгани учун қарз тўлиқ ёпилди."
            else:
                debt.amount -= amount_paid
                text = f"✅ Qisman to'lov qabul qilindi. Qolgan qarz: {debt.amount}" if store.locale == 'uz_lat' else f"✅ Қисман тўлов қабул қилинди. Қолган қарз: {debt.amount}"
                
            payment = Payment(debt_id=debt.id, amount_paid=amount_paid)
            session.add(payment)
            
            log = ActionLog(store_id=store.id, user_id=message.from_user.id, action_type="pay_part", description=f"Paid partial {amount_paid} for {debt.client_name}")
            session.add(log)
            session.commit()
            
        bot.delete_state(message.from_user.id, message.chat.id)
        bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))

    @bot.callback_query_handler(func=lambda call: call.data.startswith('editname_'))
    def process_edit_name(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        debt_id = int(callback.data.split('_')[1])
        bot.set_state(callback.from_user.id, EditDebtState.waiting_for_name, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['edit_debt_id'] = debt_id
            
        text = "Yangi ismni kiriting:" if store.locale == 'uz_lat' else "Янги исмни киритинг:"
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id)

    @bot.message_handler(state=EditDebtState.waiting_for_name)
    def save_edit_name(message: Message):
        store, role = get_user_store(message.from_user.id)
        
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            debt_id = data.get('edit_debt_id')
            
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            if debt:
                debt.client_name = message.text
                session.commit()
                text = "✅ Ism yangilandi." if store.locale == 'uz_lat' else "✅ Исм янгиланди."
                bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))
        bot.delete_state(message.from_user.id, message.chat.id)
        
    @bot.callback_query_handler(func=lambda call: call.data.startswith('editphone_'))
    def process_edit_phone(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        debt_id = int(callback.data.split('_')[1])
        bot.set_state(callback.from_user.id, EditDebtState.waiting_for_phone, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['edit_debt_id'] = debt_id
            
        text = "Yangi telefon raqamini kiriting (masalan 971234567):" if store.locale == 'uz_lat' else "Янги телефон рақамини киритинг (масалан 971234567):"
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id)

    @bot.message_handler(state=EditDebtState.waiting_for_phone)
    def save_edit_phone(message: Message):
        store, role = get_user_store(message.from_user.id)
        
        phone = message.text.replace(' ', '').replace('+', '')
        if phone.startswith('998') and len(phone) == 12:
            phone = '+' + phone
        elif len(phone) == 9 and phone.isdigit():
            phone = '+998' + phone
        else:
            text = "Raqam noto'g'ri. Iltimos 9 xonali telefon raqam kiriting." if store.locale == 'uz_lat' else "Рақам нотўғри. Илтимос 9 хонали телефон рақам киритинг."
            bot.send_message(message.chat.id, text)
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            debt_id = data.get('edit_debt_id')
            
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            if debt:
                debt.client_phone = phone
                session.commit()
                text = "✅ Telefon raqam yangilandi." if store.locale == 'uz_lat' else "✅ Телефон рақам янгиланди."
                bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))
        bot.delete_state(message.from_user.id, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith('editamount_'))
    def process_edit_amount(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        debt_id = int(callback.data.split('_')[1])
        bot.set_state(callback.from_user.id, EditDebtState.waiting_for_amount, callback.message.chat.id)
        with bot.retrieve_data(callback.from_user.id, callback.message.chat.id) as data:
            data['edit_debt_id'] = debt_id
            
        text = "Yangi summani kiriting (raqamda):" if store.locale == 'uz_lat' else "Янги суммани киритинг (рақамда):"
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id)

    @bot.message_handler(state=EditDebtState.waiting_for_amount)
    def save_edit_amount(message: Message):
        store, role = get_user_store(message.from_user.id)
        
        try:
            amount = float(message.text)
        except:
            bot.send_message(message.chat.id, "❌ Faqat raqam kiriting." if store.locale == 'uz_lat' else "❌ Фақат рақам киритинг.")
            return
            
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            debt_id = data.get('edit_debt_id')
            
        with SessionLocal() as session:
            debt = session.query(Debt).get(debt_id)
            if debt:
                debt.amount = amount
                session.commit()
                text = "✅ Summa yangilandi." if store.locale == 'uz_lat' else "✅ Сумма янгиланди."
                bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))
        bot.delete_state(message.from_user.id, message.chat.id)
        
    # Deadline editing requires a bit of state logic because it uses the calendar, which we might not want to overcomplicate for V2 right now.
    # Actually, to make it simple, we can just ask them to re-enter it, or show the calendar.
    @bot.callback_query_handler(func=lambda call: call.data.startswith('editdeadline_'))
    def process_edit_deadline(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        debt_id = int(callback.data.split('_')[1])
        
        text = "Uzr, sanani tahrirlash funksiyasi yaqinda qo'shiladi. Qolgan tahrirlardan foydalanishingiz mumkin." if store.locale == 'uz_lat' else "Узр, санани таҳрирлаш функцияси яқинда қўшилади."
        bot.answer_callback_query(callback.id, text, show_alert=True)
