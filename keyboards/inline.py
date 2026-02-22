import calendar
from datetime import datetime, timedelta
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_calendar_keyboard(year: int = None, month: int = None, locale: str = 'uz_lat'):
    now = datetime.now()
    if year is None: year = now.year
    if month is None: month = now.month
    
    builder = InlineKeyboardBuilder()
    
    # Month and Year Header
    month_names_lat = ['', 'Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyun', 'Iyul', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']
    month_names_cyr = ['', 'Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек']
    m_name = month_names_lat[month] if locale == 'uz_lat' else month_names_cyr[month]
    
    builder.row(InlineKeyboardButton(text=f"{m_name} {year}", callback_data="ignore"))
    
    # Days Header
    days_lat = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
    days_cyr = ["Ду", "Се", "Чо", "Па", "Жу", "Ша", "Як"]
    days = days_lat if locale == 'uz_lat' else days_cyr
    
    builder.row(*[InlineKeyboardButton(text=d, callback_data="ignore") for d in days])
    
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
        builder.row(*row_buttons)
        
    # Navigation
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    
    builder.row(
        InlineKeyboardButton(text="<<", callback_data=f"nav_{prev_year}_{prev_month}"),
        InlineKeyboardButton(text=">>", callback_data=f"nav_{next_year}_{next_month}")
    )
    
    return builder.as_markup()

def get_pagination_keyboard(page: int, total_pages: int, search_term: str = None):
    builder = InlineKeyboardBuilder()
    
    if total_pages > 1:
        prefix = f"page_{search_term}_" if search_term else "page_none_"
        
        prev_p = page - 1 if page > 1 else 1
        next_p = page + 1 if page < total_pages else total_pages
        
        builder.row(
            InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}{prev_p}"),
            InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="ignore"),
            InlineKeyboardButton(text="➡️", callback_data=f"{prefix}{next_p}")
        )
    return builder.as_markup()

def get_debt_action_keyboard(debt_id: int, locale: str = 'uz_lat'):
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Pay (To'liq)" if locale == 'uz_lat' else "Тўлаш (Тўлиқ)", callback_data=f"payfull_{debt_id}"),
        InlineKeyboardButton(text="Qisman to'lash" if locale == 'uz_lat' else "Қисман тўлаш", callback_data=f"paypart_{debt_id}")
    )
    return builder.as_markup()
