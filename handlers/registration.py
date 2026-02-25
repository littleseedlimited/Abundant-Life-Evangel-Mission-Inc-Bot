from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    CommandHandler,
    MessageHandler,
    filters,
    ConversationHandler,
    ContextTypes,
)
import database

# Conversation states
NAME, PHONE, EMAIL, GENDER, ADDRESS, LOCATION, MEMBER_TYPE, INTERESTS, SKILLS = range(9)

async def register_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if already registered
    user_id = update.effective_user.id
    # session_data can be used to check persistent registration if we want
    
    await update.message.reply_text(
        "✨ *Abundant Life Fellowship* ✨\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "We are excited to have you join us! Please complete this short registration to unlock all features.\n\n"
        "👤 Please enter your *Full Name*:",
        parse_mode='Markdown'
    )
    context.user_data['telegram_id'] = user_id
    return NAME

async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data['full_name'] = update.message.text
        await update.message.reply_text("📱 Great! Now, please provide your *Phone Number* (with country code):", parse_mode='Markdown')
        return PHONE
    except Exception as e:
        import logging
        logging.error(f"Error in get_name: {e}")
        return NAME

async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data['phone'] = update.message.text
        # Optional: Validate phone format here
        
        await update.message.reply_text(
            "📧 Great! Now, please enter your *Email Address*:",
            parse_mode='Markdown'
        )
        return EMAIL
    except Exception as e:
        import logging
        logging.error(f"Error in get_phone: {e}")
        await update.message.reply_text("❌ An error occurred. Please try providing your phone number again.")
        return PHONE

async def get_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['email'] = update.message.text
    reply_keyboard = [['Male', 'Female', 'Other']]
    await update.message.reply_text(
        "👤 What is your *Gender*?",
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True),
        parse_mode='Markdown'
    )
    return GENDER

async def get_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['gender'] = update.message.text
    await update.message.reply_text("🏠 Please enter your *Residential Address*:", reply_markup=ReplyKeyboardRemove(), parse_mode='Markdown')
    return ADDRESS

async def get_address(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['address'] = update.message.text
    await update.message.reply_text(
        "📍 Optional: Please share your *Location (Map Pin)* if possible, or type 'Skip' to continue:",
        parse_mode='Markdown'
    )
    return LOCATION

async def get_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.location:
        loc = update.message.location
        context.user_data['location'] = f"{loc.latitude},{loc.longitude}"
    else:
        context.user_data['location'] = "Not shared"
    
    reply_keyboard = [['Member', 'New Believer', 'Visitor']]
    await update.message.reply_text(
        "🎫 What is your *Membership Type*?",
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True),
        parse_mode='Markdown'
    )
    return MEMBER_TYPE

async def get_member_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['member_type'] = update.message.text
    await update.message.reply_text(
        "🤝 Which *Departments* are you interested in joining? (e.g. Choir, Ushering, Media, etc.) or type 'None':",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode='Markdown'
    )
    return INTERESTS

async def get_interests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['interests'] = update.message.text
    await update.message.reply_text(
        "⚒️ Do you have any specific *Skills or Volunteer Preferences*? (e.g. IT, Medical, Teaching, etc.):",
        parse_mode='Markdown'
    )
    return SKILLS

async def get_skills(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = context.user_data
    user['skills'] = update.message.text
    
    # Save to Postgres Database
    try:
        database.save_member(user)
        
        keyboard = [
            [InlineKeyboardButton("🏠 Experience the Main Menu", callback_data='main_menu')],
            [InlineKeyboardButton("💎 The Apostolic Shift", callback_data='menu_shift')]
        ]
        
        await update.message.reply_text(
            "✅ *Registration Successful!*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Welcome to the family! Your profile has been created and you now have full access to our digital services.\n\n"
            "🛡️ *Member Status:* Active\n"
            "🕊️ _We are excited to grow with you in faith._",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    except Exception as e:
        import logging
        logging.error(f"Registration Error: {e}")
        await update.message.reply_text("⚠️ *Database Busy*\nYour data was captured but we had trouble saving it. An admin will verify your registration soon.", parse_mode='Markdown')

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Registration cancelled.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

registration_handler = ConversationHandler(
    entry_points=[CommandHandler('register', register_start)],
    states={
        NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
        PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
        EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_email)],
        GENDER: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_gender)],
        ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)],
        LOCATION: [MessageHandler(filters.LOCATION | filters.TEXT, get_location)],
        MEMBER_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_member_type)],
        INTERESTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_interests)],
        SKILLS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_skills)],
    },
    fallbacks=[CommandHandler('cancel', cancel)],
)
