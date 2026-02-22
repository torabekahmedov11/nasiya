import os
import io
import pandas as pd
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, BufferedInputFile
from sqlalchemy import select

from database.database import AsyncSessionLocal
from database.models import Store, Debt
from handlers.debts import get_user_store

router = Router()

@router.message(F.text.in_(["📊 Hisobotlar (Excel)", "📊 Ҳисоботлар (Excel)"]))
async def generate_excel_report(message: Message):
    store, role = await get_user_store(message.from_user.id)
    if not store or role != "owner":
        # Only owners can generate reports
        return
        
    await message.answer("Hisobot tayyorlanmoqda..." if store.locale == 'uz_lat' else "Ҳисобот тайёрланмоқда...")
    
    async with AsyncSessionLocal() as session:
        query = select(Debt).filter_by(store_id=store.id)
        result = await session.execute(query)
        debts = result.scalars().all()
        
    if not debts:
        text = "Qarzlar mavjud emas." if store.locale == 'uz_lat' else "Қарзлар мавжуд эмас."
        await message.answer(text)
        return
        
    # Create Excel
    data = []
    for d in debts:
        data.append({
            ("Mijoz Ismi" if store.locale == 'uz_lat' else "Мижоз Исми"): d.client_name,
            "Telefon": d.client_phone,
            "Summa": d.amount,
            "Izoh": d.description,
            ("Qo'shilgan sana" if store.locale == 'uz_lat' else "Қўшилган сана"): d.created_at.strftime("%Y-%m-%d"),
            "Muddat": d.deadline.strftime("%Y-%m-%d"),
            ("Holat" if store.locale == 'uz_lat' else "Ҳолат"): "To'langan" if d.status == 'paid' else "Faol"
        })
        
    df = pd.DataFrame(data)
    
    # Save to memory
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Qarzlar')
        
    output.seek(0)
    
    file_name = f"Hisobot_{store.store_name}_{datetime.now().strftime('%Y%m%d')}.xlsx"
    document = BufferedInputFile(output.read(), filename=file_name)
    
    caption = "Sizning hisobotingiz tayyor." if store.locale == 'uz_lat' else "Сизнинг ҳисоботингиз тайёр."
    await message.answer_document(document, caption=caption)
