from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database
from services.ai_handler import generate_apostolic_shift

async def apostolic_shift_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays a transformative insight from the Apostolic Shift."""
    shift_data = await generate_apostolic_shift()
    quote = shift_data['quote']
    source = shift_data['source']

    text = (
        "💎 *THE APOSTOLIC SHIFT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{quote}\n\n"
        f"📍 *Aligned with:* {source}\n\n"
        "🕊️ _Transforming lives through spiritual alignment._"
    )
    
    keyboard = [
        [InlineKeyboardButton("🔄 Refresh Shift", callback_data='shift_refresh')],
        [InlineKeyboardButton("➡️ Proceed to Online Service", callback_data='menu_service')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    
    # Check if the text is exactly the same to avoid "Message is not modified" error
    if update.callback_query:
        if update.callback_query.message.text_markdown == text:
            await update.callback_query.answer("Your spirit is already aligned with this shift.")
            return
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
