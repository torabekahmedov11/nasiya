import math
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy import select, and_, or_, func

from database.database import AsyncSessionLocal
from database.models import Store, Staff, Debt, Payment, ActionLog
from keyboards.inline import get_calendar_keyboard, get_pagination_keyboard, get_debt_action_keyboard
from keyboards.reply import get_cancel_keyboard, get_main_keyboard

router = Router()

class AddDebtState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_amount = State()
    waiting_for_desc = State()
    waiting_for_deadline = State()

class PayDebtState(StatesGroup):
    waiting_for_amount = State()

async def get_user_store(user_id: int):
    async with AsyncSessionLocal() as session:
        # Check owner
        res = await session.execute(select(Store).filter_by(owner_id=user_id))
        store = res.scalar_one_or_none()
        if store: return store, "owner"
        # Check staff
        res = await session.execute(select(Staff).filter_by(user_id=user_id, is_active=True))
        staff = res.scalar_one_or_none()
        if staff:
            res_s = await session.execute(select(Store).filter_by(id=staff.store_id))
            return res_s.scalar_one(), "staff"
    return None, None

@router.message(F.text.in_(["➕ Qarz qo'shish", "➕ Қарз қўшиш"]))
async def add_debt_start(message: Message, state: FSMContext):
    store, role = await get_user_store(message.from_user.id)
    if not store: return
    
    await state.set_state(AddDebtState.waiting_for_name)
    text = "Mijoz ismini kiriting:" if store.locale == 'uz_lat' else "Мижоз исмини киритинг:"
    await message.answer(text, reply_markup=get_cancel_keyboard(store.locale))

@router.message(AddDebtState.waiting_for_name)
async def process_debt_name(message: Message, state: FSMContext):
    store, _ = await get_user_store(message.from_user.id)
    if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
        await state.clear()
        await message.answer("Bekor qilindi" if store.locale == 'uz_lat' else "Бекор қилинди", reply_markup=get_main_keyboard(is_owner=(_ == "owner"), locale=store.locale))
        return

    await state.update_data(client_name=message.text)
    text = "Mijoz telefon raqamini kiriting (+998... formatida):" if store.locale == 'uz_lat' else "Мижоз телефон рақамини киритинг (+998... форматида):"
    await message.answer(text)
    await state.set_state(AddDebtState.waiting_for_phone)

@router.message(AddDebtState.waiting_for_phone)
async def process_debt_phone(message: Message, state: FSMContext):
    store, _ = await get_user_store(message.from_user.id)
    if not message.text.startswith('+998') or len(message.text) != 13:
        text = "Raqam noto'g'ri. Iltimos +998 bilan boshlanuvchi 13 ta belgidan iborat raqam kiriting." if store.locale == 'uz_lat' else "Рақам нотўғри. Илтимос +998 билан бошланувчи 13 та белгидан иборат рақам киритинг."
        await message.answer(text)
        return
        
    await state.update_data(client_phone=message.text)
    text = "Qarz summasini kiriting (faqat raqam):" if store.locale == 'uz_lat' else "Қарз суммасини киритинг (фақат рақам):"
    await message.answer(text)
    await state.set_state(AddDebtState.waiting_for_amount)

@router.message(AddDebtState.waiting_for_amount)
async def process_debt_amount(message: Message, state: FSMContext):
    store, _ = await get_user_store(message.from_user.id)
    try:
        amount = float(message.text)
    except ValueError:
        text = "Iltimos, faqat raqam kiriting." if store.locale == 'uz_lat' else "Илтимос, фақат рақам киритинг."
        await message.answer(text)
        return
        
    await state.update_data(amount=amount)
    text = "Qarz haqida qisqacha izoh kiriting (masalan: 2 qop un):" if store.locale == 'uz_lat' else "Қарз ҳақида қисқача изоҳ киритинг (масалан: 2 қоп ун):"
    await message.answer(text)
    await state.set_state(AddDebtState.waiting_for_desc)

@router.message(AddDebtState.waiting_for_desc)
async def process_debt_desc(message: Message, state: FSMContext):
    store, _ = await get_user_store(message.from_user.id)
    await state.update_data(description=message.text)
    text = "Qarzni qaytarish muddatini tanlang:" if store.locale == 'uz_lat' else "Қарзни қайтариш муддатини танланг:"
    
    await message.answer(text, reply_markup=get_calendar_keyboard(locale=store.locale))
    await state.set_state(AddDebtState.waiting_for_deadline)

@router.callback_query(F.data.startswith('nav_') | F.data.startswith('date_'))
async def process_calendar(callback: CallbackQuery, state: FSMContext):
    store, role = await get_user_store(callback.from_user.id)
    if not store: return
    
    data = callback.data.split('_')
    
    if data[0] == 'nav':
        year, month = int(data[1]), int(data[2])
        await callback.message.edit_reply_markup(reply_markup=get_calendar_keyboard(year, month, store.locale))
        await callback.answer()
        return
        
    if data[0] == 'date':
        date_str = data[1] # YYYY-MM-DD
        deadline = datetime.strptime(date_str, "%Y-%m-%d")
        
        user_data = await state.get_data()
        
        async with AsyncSessionLocal() as session:
            new_debt = Debt(
                store_id=store.id,
                client_name=user_data['client_name'],
                client_phone=user_data['client_phone'],
                amount=user_data['amount'],
                description=user_data['description'],
                deadline=deadline
            )
            session.add(new_debt)
            
            # Log action
            log = ActionLog(store_id=store.id, user_id=callback.from_user.id, action_type="add_debt", description=f"Added debt for {user_data['client_name']}")
            session.add(log)
            await session.commit()
            
        await state.clear()
        text = "✅ Qarz muvaffaqiyatli saqlandi!" if store.locale == 'uz_lat' else "✅ Қарз муваффақиятли сақланди!"
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))


# ================ DEBT LIST & SEARCH =====================

async def show_debts_page(message: Message, store_id: int, page: int = 1, search_term: str = None, locale: str = 'uz_lat'):
    ITEMS_PER_PAGE = 20
    offset = (page - 1) * ITEMS_PER_PAGE
    
    async with AsyncSessionLocal() as session:
        query = select(Debt).filter_by(store_id=store_id, status='active')
        if search_term:
            query = query.filter(Debt.client_name.ilike(f"%{search_term}%"))
            
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_items = await session.scalar(count_query)
        total_pages = math.ceil(total_items / ITEMS_PER_PAGE) if total_items > 0 else 1
        
        # Get items for current page
        items = (await session.execute(query.order_by(Debt.deadline.asc()).offset(offset).limit(ITEMS_PER_PAGE))).scalars().all()
        
        if not items:
            text = "Qarzlar topilmadi." if locale == 'uz_lat' else "Қарзлар топилмади."
            await message.answer(text)
            return
            
        text = f"📋 Qarzlar ro'yxati (Sahifa {page}/{total_pages}):\n\n" if locale == 'uz_lat' else f"📋 Қарзлар рўйхати (Саҳифа {page}/{total_pages}):\n\n"
        
        now = datetime.utcnow()
        for idx, item in enumerate(items, 1):
            is_overdue = "❌" if item.deadline < now else "⌛"
            text += f"<b>{idx}. {item.client_name}</b> ({item.client_phone})\n"
            text += f"💰 Summa: {item.amount}\n"
            text += f"📅 Muddat: {item.deadline.strftime('%Y-%m-%d')} {is_overdue}\n"
            text += f"📝 Izoh: {item.description}\n"
            text += f"ID: <code>/pay_{item.id}</code> (To'lov qilish uchun bosing)\n\n"
            
        await message.answer(text, reply_markup=get_pagination_keyboard(page, total_pages, search_term))

@router.message(F.text.in_(["📋 Qarzlar ro'yxati", "📋 Қарзлар рўйхати"]))
async def list_debts(message: Message):
    store, _ = await get_user_store(message.from_user.id)
    if not store: return
    await show_debts_page(message, store.id, page=1, locale=store.locale)

@router.callback_query(F.data.startswith('page_'))
async def process_pagination(callback: CallbackQuery):
    store, _ = await get_user_store(callback.from_user.id)
    if not store: return
    
    _, search_term, page = callback.data.split('_')
    page = int(page)
    search = search_term if search_term != "none" else None
    
    await callback.message.delete()
    await show_debts_page(callback.message, store.id, page=page, search_term=search, locale=store.locale)

class SearchState(StatesGroup):
    waiting_for_term = State()

@router.message(F.text.in_(["🔍 Qidirish", "🔍 Қидириш"]))
async def search_debts_start(message: Message, state: FSMContext):
    store, _ = await get_user_store(message.from_user.id)
    if not store: return
    
    text = "Mijoz ismining bir qismini kiriting:" if store.locale == 'uz_lat' else "Мижоз исмининг бир қисмини киритинг:"
    await message.answer(text, reply_markup=get_cancel_keyboard(store.locale))
    await state.set_state(SearchState.waiting_for_term)

@router.message(SearchState.waiting_for_term)
async def process_search(message: Message, state: FSMContext):
    store, role = await get_user_store(message.from_user.id)
    
    if message.text in ["❌ Bekor qilish", "❌ Бекор қилиш"]:
        await state.clear()
        await message.answer("Bekor qilindi" if store.locale == 'uz_lat' else "Бекор қилинди", reply_markup=get_main_keyboard(is_owner=(role == "owner"), locale=store.locale))
        return
        
    await state.clear()
    await message.answer("Natijalar:" if store.locale == 'uz_lat' else "Натижалар:", reply_markup=get_main_keyboard(is_owner=(role == "owner"), locale=store.locale))
    await show_debts_page(message, store.id, page=1, search_term=message.text, locale=store.locale)

# ================ PAYMENTS =====================

@router.message(F.text.startswith('/pay_'))
async def initiate_payment(message: Message):
    store, _ = await get_user_store(message.from_user.id)
    if not store: return
    
    try:
        debt_id = int(message.text.split('_')[1])
    except:
        return
        
    async with AsyncSessionLocal() as session:
        debt = await session.get(Debt, debt_id)
        if not debt or debt.store_id != store.id or debt.status == "paid":
            text = "Qarz topilmadi yoki allaqachon to'langan." if store.locale == 'uz_lat' else "Қарз топилмади ёки аллақачон тўланган."
            await message.answer(text)
            return
            
        text = f"Mijoz: {debt.client_name}\nQarz miqdori: {debt.amount}\n\nQanday to'lov qilasiz?" if store.locale == 'uz_lat' else f"Мижоз: {debt.client_name}\nҚарз миқдори: {debt.amount}\n\nҚандай тўлов қиласиз?"
        await message.answer(text, reply_markup=get_debt_action_keyboard(debt.id, store.locale))

@router.callback_query(F.data.startswith('payfull_'))
async def process_full_payment(callback: CallbackQuery):
    store, role = await get_user_store(callback.from_user.id)
    if not store: return
    
    debt_id = int(callback.data.split('_')[1])
    
    async with AsyncSessionLocal() as session:
        debt = await session.get(Debt, debt_id)
        if not debt: return
        
        debt.status = "paid"
        
        payment = Payment(debt_id=debt.id, amount_paid=debt.amount)
        session.add(payment)
        
        log = ActionLog(store_id=store.id, user_id=callback.from_user.id, action_type="pay_full", description=f"Paid full debt {debt.amount} for {debt.client_name}")
        session.add(log)
        
        await session.commit()
        
    text = "✅ Qarz to'liq yopildi." if store.locale == 'uz_lat' else "✅ Қарз тўлиқ ёпилди."
    await callback.message.edit_text(text)
    await callback.answer()

@router.callback_query(F.data.startswith('paypart_'))
async def process_part_payment(callback: CallbackQuery, state: FSMContext):
    store, _ = await get_user_store(callback.from_user.id)
    if not store: return
    
    debt_id = int(callback.data.split('_')[1])
    await state.update_data(debt_id=debt_id)
    
    text = "To'lanayotgan summani kiriting (raqamda):" if store.locale == 'uz_lat' else "Тўланаётган суммани киритинг (рақамда):"
    await callback.message.edit_text(text)
    await state.set_state(PayDebtState.waiting_for_amount)

@router.message(PayDebtState.waiting_for_amount)
async def process_part_amount(message: Message, state: FSMContext):
    store, role = await get_user_store(message.from_user.id)
    
    try:
        amount_paid = float(message.text)
    except:
        text = "Iltimos faqat raqam kiriting." if store.locale == 'uz_lat' else "Илтимос фақат рақам киритинг."
        await message.answer(text)
        return
        
    data = await state.get_data()
    debt_id = data['debt_id']
    
    async with AsyncSessionLocal() as session:
        debt = await session.get(Debt, debt_id)
        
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
        
        await session.commit()
        
    await state.clear()
    await message.answer(text, reply_markup=get_main_keyboard(is_owner=(role=="owner"), locale=store.locale))
