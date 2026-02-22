import calendar
from datetime import datetime
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_calendar_keyboard(year: int = None, month: int = None, locale: str = 'uz_lat'):
    now = datetime.now()
    if year is None: year = now.year
    if month is None: month = now.month
    
    markup = InlineKeyboardMarkup(row_width=7)
    
    # Month and Year Header
    month_names_lat = ['', 'Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyun', 'Iyul', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']
    month_names_cyr = ['', 'Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек']
    m_name = month_names_lat[month] if locale == 'uz_lat' else month_names_cyr[month]
    
    markup.row(InlineKeyboardButton(text=f"{m_name} {year}", callback_data="ignore"))
    
    # Days Header
    days_lat = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
    days_cyr = ["Ду", "Се", "Чо", "Па", "Жу", "Ша", "Як"]
    days = days_lat if locale == 'uz_lat' else days_cyr
    
    markup.row(*[InlineKeyboardButton(text=d, callback_data="ignore") for d in days])
    
    # Calendar body
    cal = calendar.monthcalendar(year, month)
    for week in cal:
        row_buttons = []
        for day in week:
            if day == 0:
                row_buttons.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                row_buttons.append(InlineKeyboardButton(text=str(day), callback_data=f"date_{date_str}"))
        markup.row(*row_buttons)
        
    # Navigation
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    
    markup.row(
        InlineKeyboardButton(text="<<", callback_data=f"nav_{prev_year}_{prev_month}"),
        InlineKeyboardButton(text=">>", callback_data=f"nav_{next_year}_{next_month}")
    )
    
    return markup

def get_pagination_keyboard(page: int, total_pages: int, search_term: str = None, locale: str = 'uz_lat'):
    markup = InlineKeyboardMarkup()
    nav_buttons = []
    
    term = search_term if search_term else "none"
    
    if page > 1:
        text = "◀️ Oldingi" if locale == 'uz_lat' else "◀️ Олдинги"
        nav_buttons.append(InlineKeyboardButton(text=text, callback_data=f"page_{term}_{page-1}"))
    if page < total_pages:
        text = "Keyingi ▶️" if locale == 'uz_lat' else "Кейинги ▶️"
        nav_buttons.append(InlineKeyboardButton(text=text, callback_data=f"page_{term}_{page+1}"))
        
    if nav_buttons:
        markup.add(*nav_buttons)
        
    if search_term == "overdue":
        btn_text = "📨 Barchasiga SMS yuborish" if locale == 'uz_lat' else "📨 Барчасига СМС юбориш"
        markup.add(InlineKeyboardButton(text=btn_text, callback_data="bulk_sms_overdue"))
        
    return markup

def get_debt_action_keyboard(debt_id: int, locale: str = 'uz_lat'):
    markup = InlineKeyboardMarkup(row_width=2)
    # Payment options
    markup.row(
        InlineKeyboardButton(text="💸 To'liq to'lash" if locale == 'uz_lat' else "💸 Тўлиқ тўлаш", callback_data=f"payfull_{debt_id}"),
        InlineKeyboardButton(text="💳 Qisman to'lash" if locale == 'uz_lat' else "💳 Қисман тўлаш", callback_data=f"paypart_{debt_id}")
    )
    # Edit options
    markup.add(
        InlineKeyboardButton(text="✏️ Ismni o'zgartirish" if locale == 'uz_lat' else "✏️ Исмни ўзгартириш", callback_data=f"editname_{debt_id}"),
        InlineKeyboardButton(text="✏️ Telefonni o'zgartirish" if locale == 'uz_lat' else "✏️ Телефонни ўзгартириш", callback_data=f"editphone_{debt_id}"),
        InlineKeyboardButton(text="✏️ Summani o'zgartirish" if locale == 'uz_lat' else "✏️ Суммани ўзгартириш", callback_data=f"editamount_{debt_id}"),
        InlineKeyboardButton(text="📅 Sanani o'zgartirish" if locale == 'uz_lat' else "📅 Санани ўзгартириш", callback_data=f"editdeadline_{debt_id}")
    )
    return markup
