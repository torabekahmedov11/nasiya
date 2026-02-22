from telebot.types import ReplyKeyboardMarkup, KeyboardButton

def get_locale_keyboard():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    keyboard.add(KeyboardButton(text="🇺🇿 Lotin"), KeyboardButton(text="🇺🇿 Кирилл"))
    return keyboard

def get_main_keyboard(is_owner: bool = False, locale: str = 'uz_lat'):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    if locale == 'uz_lat':
        keyboard.add(KeyboardButton(text="➕ Qarz qo'shish"), KeyboardButton(text="📋 Qarzlar ro'yxati"))
        keyboard.add(KeyboardButton(text="🔍 Qidirish"))
        if is_owner:
            keyboard.add(KeyboardButton(text="👥 Xodimlar"), KeyboardButton(text="⚙️ Sozlamalar"))
            keyboard.add(KeyboardButton(text="📊 Hisobotlar (CSV)"))
    else:
        keyboard.add(KeyboardButton(text="➕ Қарз қўшиш"), KeyboardButton(text="📋 Қарзлар рўйхати"))
        keyboard.add(KeyboardButton(text="🔍 Қидириш"))
        if is_owner:
            keyboard.add(KeyboardButton(text="👥 Ходимлар"), KeyboardButton(text="⚙️ Созламалар"))
            keyboard.add(KeyboardButton(text="📊 Ҳисоботлар (CSV)"))
            
    return keyboard

def get_cancel_keyboard(locale: str = 'uz_lat'):
    text = "❌ Bekor qilish" if locale == 'uz_lat' else "❌ Бекор қилиш"
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton(text=text))
    return keyboard
