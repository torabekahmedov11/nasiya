import random
from telebot import TeleBot
from telebot.types import Message, ReplyKeyboardRemove
from telebot.handler_backends import State, StatesGroup

from database.database import SessionLocal
from database.models import Store, Staff, Tariff
from keyboards.reply import get_locale_keyboard, get_main_keyboard, get_cancel_keyboard

class RegistrationState(StatesGroup):
    waiting_for_locale = State()
    waiting_for_phone = State()
    waiting_for_store_name = State()
    
class AddStaffState(StatesGroup):
    waiting_for_staff_name = State()

def register_handlers(bot: TeleBot):
    
    @bot.message_handler(commands=['start'])
    def cmd_start(message: Message):
        user_id = message.from_user.id
        
        with SessionLocal() as session:
            store = session.query(Store).filter_by(owner_id=user_id).first()
            if store:
                bot.delete_state(user_id, message.chat.id)
                bot.send_message(
                    message.chat.id,
                    f"Xush kelibsiz, {store.store_name} egasi!" if store.locale == 'uz_lat' else f"Хуш келибсиз, {store.store_name} эгаси!",
                    reply_markup=get_main_keyboard(is_owner=True, locale=store.locale)
                )
                return
                
            staff = session.query(Staff).filter_by(user_id=user_id, is_active=True).first()
            if staff:
                staff_store = session.query(Store).filter_by(id=staff.store_id).first()
                bot.delete_state(user_id, message.chat.id)
                bot.send_message(
                    message.chat.id,
                    f"Xush kelibsiz, {staff.name}!" if staff_store.locale == 'uz_lat' else f"Хуш келибсиз, {staff.name}!",
                    reply_markup=get_main_keyboard(is_owner=False, locale=staff_store.locale)
                )
                return

        bot.send_message(
            message.chat.id,
            "👋 Assalomu alaykum! Tizimdan foydalanish uchun tilni tanlang:\n\n"
            "👋 Ассалому алайкум! Тизимдан фойдаланиш учун тилни танланг:",
            reply_markup=get_locale_keyboard()
        )
        bot.set_state(user_id, RegistrationState.waiting_for_locale, message.chat.id)

    @bot.message_handler(state=RegistrationState.waiting_for_locale)
    def process_locale(message: Message):
        if message.text not in ["🇺🇿 Lotin", "🇺🇿 Кирилл"]:
            bot.send_message(message.chat.id, "Iltimos, tugmalardan birini tanlang / Илтимос, тугмалардан бирини танланг.")
            return
            
        locale = "uz_lat" if message.text == "🇺🇿 Lotin" else "uz_cyr"
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data['locale'] = locale
        
        text = (
            "Siz do'kon egasimisiz yoki xodim?\n"
            "Agar do'kon egasi bo'lsangiz, ro'yxatdan o'tish uchun telefon raqamingizni kiriting (masalan: +998901234567)\n\n"
            "Agar xodim bo'lsangiz, xo'jayiningiz bergan 4 xonali PIN kodni kiriting."
            if locale == 'uz_lat' else
            "Сиз дўкон эгасимисиз ёки ходим?\n"
            "Агар дўкон эгаси бўлсангиз, рўйхатдан ўтиш учун телефон рақамингизни киритинг (масалан: +998901234567)\n\n"
            "Агар ходим бўлсангиз, хўжайинингиз берган 4 хонали ПИН кодни киритинг."
        )
        bot.send_message(message.chat.id, text, reply_markup=ReplyKeyboardRemove())
        bot.set_state(message.from_user.id, RegistrationState.waiting_for_phone, message.chat.id)

    @bot.message_handler(state=RegistrationState.waiting_for_phone)
    def process_phone_or_pin(message: Message):
        locale = 'uz_lat'
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            locale = data.get('locale', 'uz_lat')
        
        text = message.text.strip()
        
        if len(text) == 4 and text.isdigit():
            with SessionLocal() as session:
                staff = session.query(Staff).filter_by(temp_pin=text, is_active=False).first()
                if staff:
                    staff.user_id = message.from_user.id
                    staff.is_active = True
                    store = session.query(Store).filter_by(id=staff.store_id).first()
                    session.commit()
                    
                    bot.delete_state(message.from_user.id, message.chat.id)
                    welcome_text = f"✅ Xodim profiliga ulandingiz: {staff.name}!" if store.locale == 'uz_lat' else f"✅ Ходим профилига уландингиз: {staff.name}!"
                    bot.send_message(message.chat.id, welcome_text, reply_markup=get_main_keyboard(is_owner=False, locale=store.locale))
                else:
                    err_text = "❌ Noto'g'ri yoki allaqachon ishlatilgan PIN kod." if locale == 'uz_lat' else "❌ Нотоғри ёки аллақачон ишлатилган ПИН код."
                    bot.send_message(message.chat.id, err_text)
            return
            
        if text.startswith('+998') and len(text) == 13:
            with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
                data['phone'] = text
            msg_text = "Do'koningiz nomini kiriting:" if locale == 'uz_lat' else "Дўконингиз номини киритинг:"
            bot.send_message(message.chat.id, msg_text)
            bot.set_state(message.from_user.id, RegistrationState.waiting_for_store_name, message.chat.id)
        else:
            err_msg = "Iltimos, telefon raqamini to'g'ri formatda kiriting (+998...) yoki 4 xonali PIN kiriting." if locale == 'uz_lat' else "Илтимос, телефон рақамини тўғри форматда киритинг (+998...) ёки 4 хонали ПИН киритинг."
            bot.send_message(message.chat.id, err_msg)

    @bot.message_handler(state=RegistrationState.waiting_for_store_name)
    def process_store_name(message: Message):
        locale = 'uz_lat'
        phone = ''
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            locale = data.get('locale', 'uz_lat')
            phone = data.get('phone', '')
            
        store_name = message.text.strip()
        
        while True:
            unique_id = str(random.randint(10000, 99999))
            with SessionLocal() as session:
                if not session.query(Store).filter_by(unique_id=unique_id).first():
                    break
                    
        with SessionLocal() as session:
            # find trial tariff
            trial_tariff = session.query(Tariff).filter_by(name="trial").first()
            tariff_id = trial_tariff.id if trial_tariff else None
            
            import datetime
            sub_end = datetime.datetime.utcnow() + datetime.timedelta(days=3)
            
            new_store = Store(
                owner_id=message.from_user.id,
                phone=phone,
                unique_id=unique_id,
                store_name=store_name,
                locale=locale,
                tariff_id=tariff_id,
                subscription_end_date=sub_end
            )
            session.add(new_store)
            session.commit()
            
        bot.delete_state(message.from_user.id, message.chat.id)
        
        success_text = (
            f"✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!\n\nDo'kon: {store_name}\nSizning Unique ID: <b>{unique_id}</b>"
            if locale == 'uz_lat' else
            f"✅ Муваффақиятли рўйхатдан ўтдингиз!\n\nДўкон: {store_name}\nСизнинг Unique ID: <b>{unique_id}</b>"
        )
        
        bot.send_message(message.chat.id, success_text, reply_markup=get_main_keyboard(is_owner=True, locale=locale))

    @bot.message_handler(func=lambda msg: msg.text in ["👥 Xodimlar", "👥 Ходимлар"])
    def manage_staff(message: Message):
        user_id = message.from_user.id
        with SessionLocal() as session:
            store = session.query(Store).filter_by(owner_id=user_id).first()
            if not store: return
                
            staff_list = session.query(Staff).filter_by(store_id=store.id).all()
            
            text = "Sizning xodimlaringiz:\n\n" if store.locale == 'uz_lat' else "Сизнинг ходимларингиз:\n\n"
            for s in staff_list:
                status = "Botga ulangan" if s.is_active else f"Kutmoqda (PIN: {s.temp_pin})"
                if store.locale == 'uz_cyr':
                    status = "Ботга уланган" if s.is_active else f"Кутмоқда (ПИН: {s.temp_pin})"
                text += f"👤 {s.name} - {status}\n"
                
            text += "\nYangi xodim qo'shish uchun uning ismini yuboring:" if store.locale == 'uz_lat' else "\nЯнги ходим қўшиш учун унинг исмини юборинг:"
            
            bot.send_message(message.chat.id, text, reply_markup=get_cancel_keyboard(store.locale))
            bot.set_state(user_id, AddStaffState.waiting_for_staff_name, message.chat.id)

    @bot.message_handler(state=AddStaffState.waiting_for_staff_name)
    def add_staff_name(message: Message):
        user_id = message.from_user.id
        
        with SessionLocal() as session:
            store = session.query(Store).filter_by(owner_id=user_id).first()
            if not store: return
                
            if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
                bot.delete_state(user_id, message.chat.id)
                cancel_text = "Bekor qilindi." if store.locale == 'uz_lat' else "Бекор қилинди."
                bot.send_message(message.chat.id, cancel_text, reply_markup=get_main_keyboard(is_owner=True, locale=store.locale))
                return
                
            staff_name = message.text.strip()
            
            while True:
                pin = str(random.randint(1000, 9999))
                if not session.query(Staff).filter_by(temp_pin=pin).first():
                    break
                    
            new_staff = Staff(
                store_id=store.id,
                name=staff_name,
                temp_pin=pin
            )
            session.add(new_staff)
            session.commit()
            
            bot.delete_state(user_id, message.chat.id)
            
            success_text = f"✅ Xodim {staff_name} qo'shildi!\n\nUnga quyidagi PIN kodni bering, u botga kirib uni terishi kerak:\n<b>{pin}</b>" if store.locale == 'uz_lat' else f"✅ Ходим {staff_name} қўшилди!\n\nУнга қуйидаги ПИН кодни беринг, у ботга кириб уни териши керак:\n<b>{pin}</b>"
            bot.send_message(message.chat.id, success_text, reply_markup=get_main_keyboard(is_owner=True, locale=store.locale))
