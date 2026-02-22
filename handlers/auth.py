import random
from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy import select

from database.database import AsyncSessionLocal
from database.models import Store, Staff
from keyboards.reply import get_locale_keyboard, get_main_keyboard, get_cancel_keyboard

router = Router()

class RegistrationState(StatesGroup):
    waiting_for_locale = State()
    waiting_for_phone = State()
    waiting_for_store_name = State()
    
class StaffLoginState(StatesGroup):
    waiting_for_pin = State()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    async with AsyncSessionLocal() as session:
        # Check if user is owner
        result = await session.execute(select(Store).filter_by(owner_id=user_id))
        store = result.scalar_one_or_none()
        
        if store:
            await state.clear()
            await message.answer(
                f"Xush kelibsiz, {store.store_name} egasi!" if store.locale == 'uz_lat' else f"Хуш келибсиз, {store.store_name} эгаси!",
                reply_markup=get_main_keyboard(is_owner=True, locale=store.locale)
            )
            return
            
        # Check if user is staff
        result = await session.execute(select(Staff).filter_by(user_id=user_id, is_active=True))
        staff = result.scalar_one_or_none()
        
        if staff:
            store_result = await session.execute(select(Store).filter_by(id=staff.store_id))
            staff_store = store_result.scalar_one()
            await state.clear()
            await message.answer(
                f"Xush kelibsiz, {staff.name}!" if staff_store.locale == 'uz_lat' else f"Хуш келибсиз, {staff.name}!",
                reply_markup=get_main_keyboard(is_owner=False, locale=staff_store.locale)
            )
            return

    # If new user, welcome message
    await message.answer(
        "👋 Assalomu alaykum! Tizimdan foydalanish uchun tilni tanlang:\n\n"
        "👋 Ассалому алайкум! Тизимдан фойдаланиш учун тилни танланг:",
        reply_markup=get_locale_keyboard()
    )
    await state.set_state(RegistrationState.waiting_for_locale)

@router.message(RegistrationState.waiting_for_locale)
async def process_locale(message: Message, state: FSMContext):
    if message.text not in ["🇺🇿 Lotin", "🇺🇿 Кирилл"]:
        await message.answer("Iltimos, tugmalardan birini tanlang / Илтимос, тугмалардан бирини танланг.")
        return
        
    locale = "uz_lat" if message.text == "🇺🇿 Lotin" else "uz_cyr"
    await state.update_data(locale=locale)
    
    text = (
        "Siz do'kon egasimisiz yoki xodim?\n"
        "Agar do'kon egasi bo'lsangiz, ro'yxatdan o'tish uchun telefon raqamingizni kiriting (masalan: +998901234567)\n\n"
        "Agar xodim bo'lsangiz, xo'jayiningiz bergan 4 xonali PIN kodni kiriting."
        if locale == 'uz_lat' else
        "Сиз дўкон эгасимисиз ёки ходим?\n"
        "Агар дўкон эгаси бўлсангиз, рўйхатдан ўтиш учун телефон рақамингизни киритинг (масалан: +998901234567)\n\n"
        "Агар ходим бўлсангиз, хўжайинингиз берган 4 хонали ПИН кодни киритинг."
    )
    await message.answer(text, reply_markup=ReplyKeyboardRemove())
    await state.set_state(RegistrationState.waiting_for_phone)

@router.message(RegistrationState.waiting_for_phone)
async def process_phone_or_pin(message: Message, state: FSMContext):
    data = await state.get_data()
    locale = data.get('locale', 'uz_lat')
    
    text = message.text.strip()
    
    # If it's a 4-digit PIN
    if len(text) == 4 and text.isdigit():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Staff).filter_by(temp_pin=text, is_active=False))
            staff = result.scalar_one_or_none()
            
            if staff:
                staff.user_id = message.from_user.id
                staff.is_active = True
                
                # We need to get store locale
                store_result = await session.execute(select(Store).filter_by(id=staff.store_id))
                store = store_result.scalar_one()
                await session.commit()
                
                await state.clear()
                welcome_text = f"✅ Xodim profiliga ulandingiz: {staff.name}!" if store.locale == 'uz_lat' else f"✅ Ходим профилига уландингиз: {staff.name}!"
                await message.answer(welcome_text, reply_markup=get_main_keyboard(is_owner=False, locale=store.locale))
            else:
                err_text = "❌ Noto'g'ri yoki allaqachon ishlatilgan PIN kod." if locale == 'uz_lat' else "❌ Нотоғри ёки аллақачон ишлатилган ПИН код."
                await message.answer(err_text)
        return
        
    # If it's a phone number (rudimentary validation)
    if text.startswith('+998') and len(text) == 13:
        await state.update_data(phone=text)
        msg_text = "Do'koningiz nomini kiriting:" if locale == 'uz_lat' else "Дўконингиз номини киритинг:"
        await message.answer(msg_text)
        await state.set_state(RegistrationState.waiting_for_store_name)
    else:
        err_msg = "Iltimos, telefon raqamini to'g'ri formatda kiriting (+998...) yoki 4 xonali PIN kiriting." if locale == 'uz_lat' else "Илтимос, телефон рақамини тўғри форматда киритинг (+998...) ёки 4 хонали ПИН киритинг."
        await message.answer(err_msg)

@router.message(RegistrationState.waiting_for_store_name)
async def process_store_name(message: Message, state: FSMContext):
    data = await state.get_data()
    locale = data.get('locale', 'uz_lat')
    phone = data.get('phone')
    store_name = message.text.strip()
    
    # Generate 5-digit unique ID
    while True:
        unique_id = str(random.randint(10000, 99999))
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Store).filter_by(unique_id=unique_id))
            if not result.scalar_one_or_none():
                break
                
    async with AsyncSessionLocal() as session:
        new_store = Store(
            owner_id=message.from_user.id,
            phone=phone,
            unique_id=unique_id,
            store_name=store_name,
            locale=locale
        )
        session.add(new_store)
        await session.commit()
        
    await state.clear()
    
    success_text = (
        f"✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!\n\nDo'kon: {store_name}\nSizning Unique ID: <b>{unique_id}</b>"
        if locale == 'uz_lat' else
        f"✅ Муваффақиятли рўйхатдан ўтдингиз!\n\nДўкон: {store_name}\nСизнинг Unique ID: <b>{unique_id}</b>"
    )
    
    await message.answer(success_text, reply_markup=get_main_keyboard(is_owner=True, locale=locale))

# Handler for adding staff (Owner only)
class AddStaffState(StatesGroup):
    waiting_for_staff_name = State()

@router.message(F.text.in_(["👥 Xodimlar", "👥 Ходимлар"]))
async def manage_staff(message: Message, state: FSMContext):
    user_id = message.from_user.id
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Store).filter_by(owner_id=user_id))
        store = result.scalar_one_or_none()
        
        if not store:
            return
            
        staff_result = await session.execute(select(Staff).filter_by(store_id=store.id))
        staff_list = staff_result.scalars().all()
        
        text = "Sizning xodimlaringiz:\n\n" if store.locale == 'uz_lat' else "Сизнинг ходимларингиз:\n\n"
        for s in staff_list:
            status = "Botga ulangan" if s.is_active else f"Kutmoqda (PIN: {s.temp_pin})"
            if store.locale == 'uz_cyr':
                status = "Ботга уланган" if s.is_active else f"Кутмоқда (ПИН: {s.temp_pin})"
            text += f"👤 {s.name} - {status}\n"
            
        text += "\nYangi xodim qo'shish uchun uning ismini yuboring:" if store.locale == 'uz_lat' else "\nЯнги ходим қўшиш учун унинг исмини юборинг:"
        
        await message.answer(text, reply_markup=get_cancel_keyboard(store.locale))
        await state.set_state(AddStaffState.waiting_for_staff_name)

@router.message(AddStaffState.waiting_for_staff_name)
async def add_staff_name(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Store).filter_by(owner_id=user_id))
        store = result.scalar_one_or_none()
        if not store:
            return
            
        if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
            await state.clear()
            cancel_text = "Bekor qilindi." if store.locale == 'uz_lat' else "Бекор қилинди."
            await message.answer(cancel_text, reply_markup=get_main_keyboard(is_owner=True, locale=store.locale))
            return
            
        staff_name = message.text.strip()
        
        # Generate 4 digit pin
        while True:
            pin = str(random.randint(1000, 9999))
            res = await session.execute(select(Staff).filter_by(temp_pin=pin))
            if not res.scalar_one_or_none():
                break
                
        new_staff = Staff(
            store_id=store.id,
            name=staff_name,
            temp_pin=pin
        )
        session.add(new_staff)
        await session.commit()
        
        await state.clear()
        
        success_text = f"✅ Xodim {staff_name} qo'shildi!\n\nUnga quyidagi PIN kodni bering, u botga kirib uni terishi kerak:\n<b>{pin}</b>" if store.locale == 'uz_lat' else f"✅ Ходим {staff_name} қўшилди!\n\nУнга қуйидаги ПИН кодни беринг, у ботга кириб уни териши керак:\n<b>{pin}</b>"
        await message.answer(success_text, reply_markup=get_main_keyboard(is_owner=True, locale=store.locale))
