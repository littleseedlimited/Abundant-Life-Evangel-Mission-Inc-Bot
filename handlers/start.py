from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import config

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends a message with a sleek, unnumbered launch interface."""
    keyboard = [
        [InlineKeyboardButton("⛪ Abundant Life Church", callback_data='menu_church')],
        [InlineKeyboardButton("🤲 Arm of Hope Foundation (NGO)", callback_data='menu_ngo')],
        [
            InlineKeyboardButton("💎 Apostolic Shift", callback_data='menu_shift'),
            InlineKeyboardButton("💬 Ask ALEM AI", callback_data='menu_chatbot')
        ],
        [
            InlineKeyboardButton("💰 Digital Giving", callback_data='menu_giving'),
            InlineKeyboardButton("👤 Member Portal", callback_data='menu_member')
        ],
        [
            InlineKeyboardButton("📺 Online Service", callback_data='menu_service'),
            InlineKeyboardButton("🆘 Support", callback_data='menu_support')
        ],
        [InlineKeyboardButton("🛡️ Admin Dashboard", callback_data='menu_admin')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = (
        "✨ *ABUNDANT LIFE SUPER BOT* ✨\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome to the official digital hub of\n"
        f"*{config.CHURCH_NAME}*\n"
        "& *Arm of Hope Foundation*\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Founder: *{config.FOUNDER}*\n"
        "_Empowered by AI for a Smarter Ministry._"
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')
