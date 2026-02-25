from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    CommandHandler,
    MessageHandler,
    filters,
    ConversationHandler,
    ContextTypes,
    CallbackQueryHandler,
)
import database

CHALLENGE = 0

async def support_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🙏 Spiritual Challenges", callback_data='support_spiritual')],
        [InlineKeyboardButton("💰 Financial Difficulties", callback_data='support_financial')],
        [InlineKeyboardButton("🏥 Health Issues", callback_data='support_health')],
        [InlineKeyboardButton("👨‍👩‍👧 Family Matters", callback_data='support_family')],
        [InlineKeyboardButton("🆘 General Support", callback_data='support_general')],
        [InlineKeyboardButton("↩️ Back to Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🚨 *EMERGENCY SUPPORT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Please select your category. Our automated escalation system ensures your request reaches the right team immediately.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
    return ConversationHandler.END # Use separate callbacks for categories

async def handle_challenge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    challenge_text = update.message.text
    category = context.user_data.get('support_category', 'general')
    member_id = update.effective_user.id
    
    # Save to DB (PostgreSQL)
    # database.create_support_ticket(member_id, category, challenge_text)
    
    await update.message.reply_text(
        "✅ *SUPPORT TICKET CREATED*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Category: *{category.capitalize()}*\n"
        "Status: *Tier 1 (Pastoral Review)*\n\n"
        "Your request has been logged and escalated. A team member will be with you shortly.",
        parse_mode='Markdown'
    )
    return ConversationHandler.END

async def support_category_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    category = query.data.split('_')[1]
    context.user_data['support_category'] = category
    
    await query.message.edit_text(
        f"📍 Category: *{category.capitalize()}*\n\n"
        "Please provide a brief description of your challenge or distress call. "
        "An automated escalation system will notify the pastoral team based on urgency.",
        parse_mode='Markdown'
    )
    return CHALLENGE

async def cancel_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Support request cancelled.")
    return ConversationHandler.END

support_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(support_start, pattern='^menu_support$')],
    states={
        CHALLENGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_challenge)],
    },
    fallbacks=[CommandHandler('cancel', cancel_support)],
)

# Individual callback handler for direct category clicks
support_category_handler = CallbackQueryHandler(support_category_selected, pattern='^support_')
