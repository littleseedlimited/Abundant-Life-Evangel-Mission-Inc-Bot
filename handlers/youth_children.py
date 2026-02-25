from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database
import config

async def youth_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the Youth and Adolescent section."""
    keyboard = [
        [InlineKeyboardButton("📖 Daily Devotional", callback_data='youth_devotional')],
        [InlineKeyboardButton("🔥 Youth Events", callback_data='youth_events')],
        [InlineKeyboardButton("🎓 Career guidance", callback_data='youth_career')],
        [InlineKeyboardButton("🔥 Youth Sermons", callback_data='youth_sermons')],
        [InlineKeyboardButton("💬 Peer Chat (Companion)", callback_data='menu_chatbot')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church')]
    ]
    text = (
        "🚀 *YOUTH & ADOLESCENT HUB*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome to the generation of fire! Deepen your career, faith, and purpose here."
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def children_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the Children section."""
    keyboard = [
        [InlineKeyboardButton("🎨 Bible Stories", callback_data='game_story_menu')],
        [InlineKeyboardButton("🧩 Kids Bible Quiz", callback_data='quiz_cat_Kids')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church')]
    ]
    text = (
        "🌈 *KIDS KINGDOM*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Growing in the Word with joy! Stories of **obedience, respect, and family love** tailored for you."
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def notice_board(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the public Notice Board with Leaderboard."""
    leaderboard = database.get_quiz_leaderboard(limit=5)
    
    lb_text = ""
    if not leaderboard:
        lb_text = "_No scores recorded yet. Be the first!_"
    else:
        for i, (name, score) in enumerate(leaderboard, 1):
            emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "✨"
            lb_text += f"{emoji} *{name}* — {score} pts\n"

    text = (
        "📢 *ALEM NOTICE BOARD*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🌟 *BIBLE QUIZ LEADERBOARD*\n"
        f"{lb_text}\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🔥 _Keep studying to show yourself approved!_"
    )
    keyboard = [[InlineKeyboardButton("🎮 Play Quiz", callback_data='game_quiz_start')], [InlineKeyboardButton("↩️ Back", callback_data='main_menu')]]
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
async def youth_events(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays upcoming youth events from the database."""
    events = database.get_all_youth_events()
    
    if not events:
        text = (
            "🔥 *YOUTH & ADOLESCENT EVENTS*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Stay tuned! We are preparing powerful spiritual encounters for you. Check back soon for the next Apostolic Shift event."
        )
    else:
        text = "🔥 *UPCOMING YOUTH ENCOUNTERS*\n━━━━━━━━━━━━━━━━━━━━\n\n"
        for ev in events:
            e_id, title, desc, edate, etime, loc = ev
            text += (
                f"📅 *{title}*\n"
                f"📍 Location: {loc}\n"
                f"⏰ Time: {edate} at {etime}\n"
                f"📝 _{desc}_\n\n"
            )
        text += "📍 *Come expecting a shift!*"

    keyboard = [[InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu'), InlineKeyboardButton("↩️ Back", callback_data='youth_menu')]]
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def youth_devotional(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the youth daily devotional."""
    text = (
        "📖 *YOUTH DAILY DEVOTIONAL*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Align your day with the Apostolic Shift. Each day, we bring a word of power and purpose to guide your journey.\n\n"
        "📍 *Today's Focus:* Purpose over Pleasure\n"
        "📜 *Scripture:* Ecclesiastes 12:1\n\n"
        "_Remember now thy Creator in the days of thy youth..._"
    )
    keyboard = [[InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu'), InlineKeyboardButton("↩️ Back", callback_data='youth_menu')]]
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
