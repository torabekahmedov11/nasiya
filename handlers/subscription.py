from datetime import datetime
from telebot import TeleBot
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from telebot.handler_backends import BaseMiddleware

from database.database import SessionLocal
from database.models import Store, Staff, Tariff
from handlers.debts import get_user_store

class SubscriptionMiddleware(BaseMiddleware):
    def __init__(self, bot):
        self.update_types = ['message', 'callback_query']
        self.bot = bot
        
    def pre_process(self, message, data):
        # Ignore for commands related to auth or start
        if isinstance(message, Message):
            if message.text and (message.text.startswith('/start') or message.text.startswith('/admin') or message.text == 'Obuna'):
                return
        
        user_id = message.from_user.id
        store, _ = get_user_store(user_id)
        
        if not store:
            return  # not registered, auth handlers will handle
            
        now = datetime.utcnow()
        if store.subscription_end_date and store.subscription_end_date < now:
            # Block
            text = (
                "❌ <b>Obunangiz muddati tugagan!</b>\n"
                "Iltimos botdan foydalanishni davom ettirish uchun obunani yangilang."
                if store.locale == 'uz_lat' else 
                "❌ <b>Обунангиз муддати тугаган!</b>\n"
                "Илтимос ботдан фойдаланишни давом эттириш учун обунани янгиланг."
            )
            
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("🌟 Obunani uzaytirish" if store.locale == 'uz_lat' else "🌟 Обунани узайтириш", callback_data="buy_subscription"))
            
            if isinstance(message, Message):
                self.bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode="HTML")
                # Cancel the current handler flow by raising Stop... Oh telebot doesn't have an easy Exception to stop.
                # Actually, telebot's BaseMiddleware cannot easily prevent handler execution unless we raise an Exception or use cancelUpdate.
                # Returning False or something might not stop it. Let's explore if raising Exception works, or we will have to use cancel_handler = True ?
                # In TeleBot >= 4.0, raising telebot.handler_backends.CancelUpdate() works
                from telebot.handler_backends import CancelUpdate
                raise CancelUpdate()
            elif isinstance(message, CallbackQuery):
                if message.data != "buy_subscription":
                    self.bot.send_message(message.message.chat.id, text, reply_markup=markup, parse_mode="HTML")
                    from telebot.handler_backends import CancelUpdate
                    raise CancelUpdate()
        
    def post_process(self, message, data, exception):
        pass


def register_handlers(bot: TeleBot):
    
    bot.setup_middleware(SubscriptionMiddleware(bot))
    
    @bot.message_handler(func=lambda msg: msg.text in ["🌟 Obuna", "🌟 Обуна", "/obuna"])
    def cmd_subscription(message: Message):
        store, _ = get_user_store(message.from_user.id)
        if not store: return
        show_subscription_menu(bot, message.chat.id, store)
        
    @bot.callback_query_handler(func=lambda call: call.data == "buy_subscription")
    def buy_sub_cb(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        show_subscription_menu(bot, callback.message.chat.id, store, edit_msg_id=callback.message.message_id)
        
    def show_subscription_menu(bot, chat_id, store, edit_msg_id=None):
        with SessionLocal() as session:
            tariffs = session.query(Tariff).filter(Tariff.name != "trial").all()
            
        text = "Sizning obunangiz holati:\n\n" if store.locale == 'uz_lat' else "Сизнинг обунангиз ҳолати:\n\n"
        if store.subscription_end_date:
            text += f"Tugash vaqti: <b>{store.subscription_end_date.strftime('%Y-%m-%d')}</b>\n"
        else:
            text += "Obuna muddati kiritilmagan.\n"
            
        text += "\nTarifni tanlang:" if store.locale == 'uz_lat' else "\nТарифни танланг:"
        
        markup = InlineKeyboardMarkup()
        for t in tariffs:
            markup.add(InlineKeyboardButton(f"{t.name.upper()} - {t.price:,.0f} UZS", callback_data=f"buy_plan_{t.id}"))
            
        if edit_msg_id:
            bot.edit_message_text(text, chat_id, edit_msg_id, reply_markup=markup, parse_mode="HTML")
        else:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("buy_plan_"))
    def process_buy_plan(callback: CallbackQuery):
        store, _ = get_user_store(callback.from_user.id)
        if not store: return
        
        plan_id = int(callback.data.split('_')[2])
        
        with SessionLocal() as session:
            tariff = session.query(Tariff).get(plan_id)
            if not tariff: return
            
            # Here we just pseudo-buy it
            import datetime
            now = datetime.datetime.utcnow()
            
            if not store.subscription_end_date or store.subscription_end_date < now:
                new_date = now + datetime.timedelta(days=30)
            else:
                new_date = store.subscription_end_date + datetime.timedelta(days=30)
                
            store_to_update = session.query(Store).get(store.id)
            store_to_update.tariff_id = tariff.id
            store_to_update.subscription_end_date = new_date
            session.commit()
            
        text = f"✅ <b>{tariff.name.upper()}</b> tarifi xarid qilindi!\nKeyingi to'lov sanasi: {new_date.strftime('%Y-%m-%d')}"
        bot.edit_message_text(text, callback.message.chat.id, callback.message.message_id, parse_mode="HTML")
