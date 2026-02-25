from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database

async def library_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🔊 Sermon Player", callback_data='library_player')],
        [InlineKeyboardButton("🌐 Multi-language Content", callback_data='library_local_lang')],
        [InlineKeyboardButton("📚 Bible Resources", callback_data='library_bible')],
        [InlineKeyboardButton("🎮 Bible Games (ALEM Play)", callback_data='bible_games')],
        [InlineKeyboardButton("📰 Church Publications", callback_data='library_pubs')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.callback_query.message.edit_text(
        "📖 *DIGITAL LIBRARY*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome to the multi-language spiritual hub. Access sermons, Bible resources, "
        "and publications to nurture your faith and knowledge.",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def library_player_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🔍 Search Archive", callback_data='library_search')],
        [InlineKeyboardButton("🎵 My Playlist", callback_data='library_playlist')],
        [InlineKeyboardButton("⬇️ Downloads", callback_data='library_downloads')],
        [InlineKeyboardButton("↩️ Back", callback_data='church_library'), InlineKeyboardButton("➡️ Proceed", callback_data='library_bible')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🔊 *SERMON PLAYER*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Stream or download life-changing messages from Apostle Eugene Ogu.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def library_bible_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📖 Search Scriptures", callback_data='bible_search_entry')],
        [InlineKeyboardButton("🎮 Play Bible Games", callback_data='bible_games')],
        [InlineKeyboardButton("📲 Open in Bible Apps", callback_data='bible_apps')],
        [InlineKeyboardButton("📘 Daily Manna Reading", callback_data='bible_reading')],
        [InlineKeyboardButton("↩️ Back", callback_data='church_library'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "📚 *ALEM BIBLE SUITE*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Explore the Holy Scriptures, connect with spiritual apps, and deepen your daily study.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def bible_games_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("❓ ALEM Bible Quiz", callback_data='game_quiz_start')],
        [InlineKeyboardButton("🎭 Bible Stories (Illustrated)", callback_data='game_story_menu')],
        [InlineKeyboardButton("↩️ Back", callback_data='church_library')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🎮 *ALEM PLAY: BIBLE GAMES*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Engage your mind and spirit with biblical challenges and immersive stories.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def bible_apps_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📲 Open YouVersion", url="https://www.bible.com/bible/111/GEN.1.KJV")],
        [InlineKeyboardButton("📘 Blue Letter Bible", url="https://www.blueletterbible.org/")],
        [InlineKeyboardButton("⛪ Bible Gateway", url="https://www.biblegateway.com/")],
        [InlineKeyboardButton("↩️ Back", callback_data='library_bible')]
    ]
    await update.callback_query.message.edit_text(
        "📲 *CONNECT BIBLE APPS*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Launch your favorite study tools directly for deeper research and offline access.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def library_pubs_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📰 Monthly Magazine", callback_data='pubs_magazine')],
        [InlineKeyboardButton("💎 Apostle's Messages", callback_data='pubs_apostle')],
        [InlineKeyboardButton("🌟 Testimony Archives", callback_data='pubs_testimonies')],
        [InlineKeyboardButton("↩️ Back", callback_data='church_library'), InlineKeyboardButton("➡️ Proceed", callback_data='menu_shift')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "📰 *CHURCH PUBLICATIONS*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Stay updated with our latest magazines, messages, and testimonies of God's goodness.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def list_publications(update: Update, context: ContextTypes.DEFAULT_TYPE, pub_type: str):
    """Generic function to list publications by type."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, title, media_url FROM library WHERE content_type = ? ORDER BY created_at DESC LIMIT 10",
        (pub_type,)
    )
    items = cursor.fetchall()
    conn.close()
    
    keyboard = []
    if not items:
        text = f"📭 No *{pub_type}s* found yet.\nCheck back later!"
    else:
        text = f"📰 *ALEM {pub_type.upper()}S*\n━━━━━━━━━━━━━━━━━━━━\nSelect an item to view:"
        for p_id, title, url in items:
            keyboard.append([InlineKeyboardButton(f"📄 {title}", url=url if url and url != 'None' else None, callback_data=f'view_pub_{p_id}' if not url or url == 'None' else None)])
    
    keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='library_pubs')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def pubs_magazine(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_publications(update, context, "Magazine")

async def pubs_apostle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_publications(update, context, "Apostle Message")

async def pubs_testimonies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_publications(update, context, "Testimony")

async def list_sermons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Fetch from DB
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, preacher FROM sermons ORDER BY date DESC LIMIT 5")
    sermons = cursor.fetchall()
    conn.close()
    
    keyboard = []
    if not sermons:
        text = "📭 No sermons available at the moment.\nCheck back later!"
    else:
        text = "🔊 *LATEST SERMONS*\n━━━━━━━━━━━━━━━━━━━━\nSelect a message to listen:"
        for s_id, title, preacher in sermons:
            keyboard.append([InlineKeyboardButton(f"🔊 {title} - {preacher}", callback_data=f'play_{s_id}')])
    
    keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='church_library'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def search_library(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text
    # database.search_library(query) logic...
    await update.message.reply_text(
        f"🔍 *Search Results for:* '{query}'\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "• Results list coming soon...",
        parse_mode='Markdown'
    )

async def play_sermon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    sermon_id = query.data.split('_')[1]
    
    # In a real scenario, we send the audio file from S3/Cloudinary or TG File ID
    await query.message.reply_text(
        "🔊 *Playing Sermon...*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Title: [Sermon Title Placeholder]\n"
        "Language: English (Local translations available via menu)",
        parse_mode='Markdown'
    )
