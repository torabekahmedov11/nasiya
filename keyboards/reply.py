from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_locale_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🇺🇿 Lotin"), KeyboardButton(text="🇺🇿 Кирилл")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

def get_main_keyboard(is_owner: bool = False, locale: str = 'uz_lat'):
    if locale == 'uz_lat':
        btns = [
            [KeyboardButton(text="➕ Qarz qo'shish"), KeyboardButton(text="📋 Qarzlar ro'yxati")],
            [KeyboardButton(text="🔍 Qidirish")]
        ]
        if is_owner:
            btns.append([KeyboardButton(text="👥 Xodimlar"), KeyboardButton(text="⚙️ Sozlamalar")])
            btns.append([KeyboardButton(text="📊 Hisobotlar (Excel)")])
    else:
        btns = [
            [KeyboardButton(text="➕ Қарз қўшиш"), KeyboardButton(text="📋 Қарзлар рўйхати")],
            [KeyboardButton(text="🔍 Қидириш")]
        ]
        if is_owner:
            btns.append([KeyboardButton(text="👥 Ходимлар"), KeyboardButton(text="⚙️ Созламалар")])
            btns.append([KeyboardButton(text="📊 Ҳисоботлар (Excel)")])
            
    return ReplyKeyboardMarkup(keyboard=btns, resize_keyboard=True)

def get_cancel_keyboard(locale: str = 'uz_lat'):
    text = "❌ Bekor qilish" if locale == 'uz_lat' else "❌ Бекор қилиш"
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text)]],
        resize_keyboard=True
    )
