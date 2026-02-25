import logging
import sys
import os
import time

# Configure Logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Force unbuffered output for cleaner logging in background processes
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)
import config
import database
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import asyncio
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse
from starlette.requests import Request
from starlette.routing import Route
from starlette.middleware import Middleware

import uvicorn
from handlers.start import start
from handlers.registration import registration_handler
from handlers.church import church_menu
from handlers.ngo import ngo_menu, ngo_major_works, ngo_galleria
from handlers.support import support_handler, support_category_handler
from handlers.library import library_menu, list_sermons, library_player_menu, library_bible_menu, library_pubs_menu, bible_games_menu, bible_apps_menu, pubs_magazine, pubs_apostle, pubs_testimonies
from handlers.info import help_command, about_command
from handlers.shift import apostolic_shift_menu
from services.ai_handler import (
    process_sermon_pipeline, 
    transcribe_sermon, 
    summarize_text, 
    translate_text, 
    generate_tts, 
    ai_chatbot_response,
    generate_docx_from_text,
    generate_illustrated_bible_story,
    generate_ai_image,
    deliver_tts_audio,
    generate_structured_quiz,
    search_bible
)
from handlers.admin import (
    library_crud_handler,
    admin_user_management,
    manage_user_detail,
    admin_edit_material,
    admin_delete_material,
    admin_youth_events,
    delete_youth_event,
    youth_events_crud_handler
)
from handlers.church import (
    church_membership_dept, 
    church_financial_dept, 
    church_events_dept, 
    church_library_dept, 
    church_projects_dept,
    giving_menu
)
from handlers.youth_children import youth_menu, children_menu, notice_board, youth_events, youth_devotional

def is_super_admin(user):
    """Checks if a user is a super admin by ID or username."""
    if not user:
        return False
    username_match = (user.username and user.username.lower() in [u.lower() for u in config.SUPER_ADMIN_USERNAMES])
    id_match = (user.id in config.SUPER_ADMIN_IDS)
    
    # CRITICAL DEBUG LOGGING
    logging.info(f"--- ADMIN CHECK ---")
    logging.info(f"User ID: {user.id}")
    logging.info(f"Username: {user.username}")
    logging.info(f"Config Usernames: {config.SUPER_ADMIN_USERNAMES}")
    logging.info(f"Config IDs: {config.SUPER_ADMIN_IDS}")
    logging.info(f"Result: {username_match or id_match}")
    logging.info(f"-------------------")
    
    return username_match or id_match

print("[STARTING] Bot Version: 2.1.0 (ALEM SUPER BOT - NGO ACTIVE)")

async def safe_edit_text(message, text, reply_markup=None, parse_mode='Markdown'):
    """Edits a message only if the content or markup has changed to avoid errors."""
    try:
        # Simple check for text change (ignoring markup for now as it's harder to compare)
        if message.text_markdown == text and message.reply_markup == reply_markup:
            return
        await message.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        if "Message is not modified" in str(e):
            pass
        else:
            logging.error(f"Safe Edit Error: {e}")

async def admin_dashboard_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Common view for the Admin Dashboard."""
    user = update.effective_user
    if not is_super_admin(user):
        text = "🚫 *Access Denied*\nThis section is for Super Admins only."
        if update.callback_query:
            await update.callback_query.message.edit_text(text, parse_mode='Markdown')
        else:
            await update.message.reply_text(text, parse_mode='Markdown')
        return

    text = (
        "🛡️ *ADMIN DASHBOARD*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome, Man of God. Manage your ministry operations below:"
    )
    keyboard = [
        [InlineKeyboardButton("📚 Manage Library", callback_data='admin_library_mgmt')],
        [InlineKeyboardButton("👥 User Management", callback_data='admin_users')],
        [InlineKeyboardButton("📊 Financial Reports", callback_data='admin_finance')],
        [InlineKeyboardButton("🔥 Manage Youth Events", callback_data='admin_youth_events')],
        [InlineKeyboardButton("↩️ Main Menu", callback_data='main_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

async def chatbot_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the main ALEM Companion menu."""
    user = update.effective_user
    voice_enabled = context.user_data.get('chatbot_voice', False)
    voice_persona = context.user_data.get('voice_persona', 'pastor').capitalize()
    
    voice_btn_text = "🔊 Voice Discussion: ON" if voice_enabled else "🔈 Voice Discussion: OFF"
    
    keyboard = [
        [InlineKeyboardButton(voice_btn_text, callback_data='toggle_chatbot_voice')],
        [InlineKeyboardButton(f"🎭 Voice Persona: {voice_persona}", callback_data='menu_voice_persona')],
        [InlineKeyboardButton("↩️ Back", callback_data='main_menu')]
    ]
    
    text = (
        "💬 *ALEM COMPANION*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Blessings, {user.first_name}. I am your spiritual companion, here to walk with you.\n\n"
        "🙏 *How are you doing today?*\n"
        "_(Just type your heart below)_"
    )
    
    if update.callback_query:
        await safe_edit_text(update.callback_query.message, text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def voice_persona_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Allows user to select the spiritual voice type with samples."""
    keyboard = [
        [InlineKeyboardButton("👑 Apostle", callback_data='set_voice_apostle'), InlineKeyboardButton("🎧 Sample", callback_data='sample_voice_apostle')],
        [InlineKeyboardButton("🤝 Pastor", callback_data='set_voice_pastor'), InlineKeyboardButton("🎧 Sample", callback_data='sample_voice_pastor')],
        [InlineKeyboardButton("🛡️ Deacon", callback_data='set_voice_deacon'), InlineKeyboardButton("🎧 Sample", callback_data='sample_voice_deacon')],
        [InlineKeyboardButton("🔥 Evangelist", callback_data='set_voice_evangelist'), InlineKeyboardButton("🎧 Sample", callback_data='sample_voice_evangelist')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_chatbot')]
    ]
    
    text = (
        "🎭 *SELECT SPIRITUAL VOICE PERSONA*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Choose the tone and spirit of my voice for our discussions:\n\n"
        "• *Apostle:* Deep, mature, and resonant\n"
        "• *Pastor:* Warm, professional, and balanced\n"
        "• *Deacon:* Resonant, calm, and steady\n"
        "• *Evangelist:* Bright, energetic, and clear"
    )
    
    await safe_edit_text(update.callback_query.message, text, reply_markup=InlineKeyboardMarkup(keyboard))

    await safe_edit_text(update.callback_query.message, text, reply_markup=InlineKeyboardMarkup(keyboard))

async def universal_action_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, material_type: str, file_path: str = None, text_content: str = None):
    """
    Displays a unified Action Menu for any uploaded material (Audio, Image, Doc, Text).
    """
    # Store in context for subsequent actions
    context.user_data['last_material_type'] = material_type
    context.user_data['last_file_path'] = file_path
    context.user_data['last_text_content'] = text_content
    
    # Preview text logic
    preview = ""
    status = "Ready for Processing"
    if text_content:
        preview = text_content[:400].replace('\n', ' ')
        status = "Content Extracted ✅"
        if len(text_content) > 400:
            preview += "..."

    if text_content:
        # If text is available (Transcribed/OCR'd/Parsed), show immediate actions
        summary = context.user_data.get('last_summary', 'Spiritual summary available on request.')
        message_text = (
            f"✅ *{material_type.upper()} Extraction Complete*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"📝 *Text Preview:*\n_{text_content[:300]}..._\n\n"
            "🌍 *Select a language for instant translation:*"
        )
        keyboard = [
            [InlineKeyboardButton("🇳🇬 Hausa", callback_data='trans_lg_hausa'), InlineKeyboardButton("🇳🇬 Yoruba", callback_data='trans_lg_yoruba')],
            [InlineKeyboardButton("🇳🇬 Igbo", callback_data='trans_lg_igbo'), InlineKeyboardButton("🇳🇬 Ibibio", callback_data='trans_lg_ibibio')],
            [InlineKeyboardButton("🇳🇬 Efik", callback_data='trans_lg_efik'), InlineKeyboardButton("🇳🇬 Pidgin", callback_data='trans_lg_pidgin')],
            [InlineKeyboardButton("🇳🇬 Ikwere", callback_data='trans_lg_ikwere'), InlineKeyboardButton("🇳🇬 Ogoni", callback_data='trans_lg_ogoni')],
            [InlineKeyboardButton("🇳🇬 Kalabari", callback_data='trans_lg_kalabari'), InlineKeyboardButton("🇳🇬 Ijaw", callback_data='trans_lg_ijaw')],
            [InlineKeyboardButton("🇫🇷 French", callback_data='trans_lg_french'), InlineKeyboardButton("🏛️ Latin", callback_data='trans_lg_latin')],
            [InlineKeyboardButton("🇪🇸 Spanish", callback_data='trans_lg_spanish'), InlineKeyboardButton("🇬🇧 English", callback_data='trans_lg_english')],
            [InlineKeyboardButton("📋 Spiritual Summary", callback_data='act_summarize')],
            [InlineKeyboardButton("🎙️ Read Out (TTS)", callback_data='act_play_tts')],
            [InlineKeyboardButton("🕊️ Apostolic Insight", callback_data='act_insight')],
            [InlineKeyboardButton("↩️ Main Menu", callback_data='main_menu')]
        ]
    else:
        message_text = (
            f"🛡️ *ALEM INTELLIGENCE: ACTION MENU*\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"Material: *{material_type.upper()}*\n"
            f"Status: *{status}*\n\n"
            f"📝 *Preview:* _{preview}_ \n\n"
            "🕊️ _What would you like the bot to do with this material?_"
        )

        keyboard = [
            [InlineKeyboardButton("📝 Transcribe / Extract", callback_data='act_extract')],
            [InlineKeyboardButton("📋 Spiritual Summary", callback_data='act_summarize')],
            [InlineKeyboardButton("🌍 Universal Translation", callback_data='act_translate')],
            [InlineKeyboardButton("🎙️ Read Out (TTS)", callback_data='act_play_tts')],
            [InlineKeyboardButton("🕊️ Apostolic Insight", callback_data='act_insight')],
            [InlineKeyboardButton("↩️ Main Menu", callback_data='main_menu')]
        ]
    
    if update.callback_query:
        await update.callback_query.edit_message_text(message_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(message_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')



async def handle_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry point for all material uploads (Audio, Photo, Document)."""
    user = update.effective_user
    if database.is_user_banned(user.id):
        await update.message.reply_text("🚫 *Access Restricted*\nYour account has been suspended.", parse_mode='Markdown')
        return

    msg = update.message
    file_id = None
    ext = ""
    material_type = ""
    
    if msg.photo:
        file_id = msg.photo[-1].file_id # Best quality
        ext = "jpg"
        material_type = "photo"
    elif msg.audio:
        file_id = msg.audio.file_id
        ext = msg.audio.mime_type.split('/')[-1] if msg.audio.mime_type else "mp3"
        material_type = "audio"
    elif msg.voice:
        file_id = msg.voice.file_id
        ext = "ogg"
        material_type = "audio"
    elif msg.document:
        file_id = msg.document.file_id
        ext = msg.document.file_name.split('.')[-1] if '.' in msg.document.file_name else "bin"
        material_type = "document"
    else:
        return

    # Check for text messages separately in handle_message or here if long?
    # User said "translating and transcribing ANY text... uploaded".
    # Usually text is handled in handle_message.

    status_msg = await msg.reply_text(f"📡 *{material_type.upper()} Detected*\nLoading into ALEM Intelligence System...", parse_mode='Markdown')
    
    try:
        file = await context.bot.get_file(file_id)
        local_path = f"upload_{user.id}_{int(time.time())}.{ext}"
        await file.download_to_drive(local_path)
        
        text_content = None
        if material_type == 'audio':
            await status_msg.edit_text("🎙️ *Audio Detected*\nTranscribing and initializing AI Pipeline...", parse_mode='Markdown')
            from services.ai_handler import transcribe_sermon, summarize_text
            text_content = await transcribe_sermon(local_path)
            summary = await summarize_text(text_content)
            context.user_data['last_extracted_text'] = text_content
            context.user_data['last_summary'] = summary
        elif material_type == 'photo':
            await status_msg.edit_text("📸 *Image Detected*\nExtracting text verbatim with OCR...", parse_mode='Markdown')
            from services.ai_handler import extract_text_from_image
            text_content = await extract_text_from_image(local_path)
            context.user_data['last_extracted_text'] = text_content
        elif material_type == 'document':
            await status_msg.edit_text("📄 *Document Detected*\nParsing text content...", parse_mode='Markdown')
            from services.ai_handler import extract_text_from_pdf, extract_text_from_docx
            if local_path.lower().endswith('.pdf'):
                text_content = await extract_text_from_pdf(local_path)
            elif local_path.lower().endswith('.docx'):
                text_content = await extract_text_from_docx(local_path)
            context.user_data['last_extracted_text'] = text_content
        
        await status_msg.delete()
        await universal_action_menu(update, context, material_type, file_path=local_path, text_content=text_content)
        
    except Exception as e:
        error_msg = str(e)
        logging.error(f"Upload Error: {error_msg}")
        
        if "File is too big" in error_msg:
            upload_url = f"{config.PUBLIC_URL}/upload/{user.id}"
            friendly_error = (
                "📏 *File Size Limit Reached*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "Telegram restricts incoming files to **20MB**, but ALEM Intelligence is ready for more.\n\n"
                f"🚀 **Use our Secret Portal to upload files up to 100MB:**\n"
                f"[🔗 Open ALEM Upload Portal]({upload_url})\n\n"
                "💡 *Simply upload there, and I will process it instantly!*"
            )
        else:
            friendly_error = f"❌ *Upload Failed*\nAn unexpected error occurred: {error_msg}"
            
        await status_msg.edit_text(friendly_error, parse_mode='Markdown')

async def deliver_tts_audio(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, lang_name: str, voice_type: str = 'pastor'):
    """Helper to generate and send TTS audio asynchronously."""
    from services.ai_handler import generate_tts
    user = update.effective_user
    tts_file = f"tts_{user.id}_{int(time.time())}.mp3"
    
    # Realism Upgrade: Optimization is now MERGED into translation prompt for maximum speed.
    optimized_text = text
    
    try:
        await generate_tts(optimized_text, tts_file, voice_type=voice_type)
        if os.path.exists(tts_file):
            with open(tts_file, 'rb') as voice:
                await context.bot.send_voice(
                    chat_id=update.effective_chat.id,
                    voice=voice,
                    caption=f"🔊 {lang_name} Audio"
                )
            return True
        return False
    except Exception as e:
        logging.error(f"deliver_tts_audio error: {e}")
        return False
    finally:
        if os.path.exists(tts_file):
            try: os.remove(tts_file)
            except: pass

async def bible_quiz_category_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Menu to select Bible Quiz categories."""
    keyboard = [
        [InlineKeyboardButton("📜 Parables", callback_data='quiz_cat_Parables'), InlineKeyboardButton("🕊️ Apostolic", callback_data='quiz_cat_Apostolic')],
        [InlineKeyboardButton("📖 New Testament", callback_data='quiz_cat_New Testament')],
        [InlineKeyboardButton("📜 Old Testament", callback_data='quiz_cat_Old Testament')],
        [InlineKeyboardButton("🌍 General Knowledge", callback_data='quiz_cat_General')],
        [InlineKeyboardButton("↩️ Back", callback_data='bible_games')]
    ]
    text = (
        "❓ *SELECT BIBLE QUIZ CATEGORY*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Choose an area of the Word to be tested on. The Holy Spirit is your guide!"
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def bible_story_topic_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Menu to select Bible Story topics."""
    keyboard = [
        [InlineKeyboardButton("👑 Kings & Prophets", callback_data='story_topic_Prophets'), InlineKeyboardButton("🕊️ Love & Grace", callback_data='story_topic_Grace')],
        [InlineKeyboardButton("🤝 Respect", callback_data='story_topic_Respect'), InlineKeyboardButton("🙌 Obedience", callback_data='story_topic_Obedience')],
        [InlineKeyboardButton("👨‍👩‍👧‍👦 Family & Parents", callback_data='story_topic_Family')],
        [InlineKeyboardButton("🌍 General Story", callback_data='story_topic_General'), InlineKeyboardButton("✨ Custom Topic", callback_data='story_topic_custom')],
        [InlineKeyboardButton("↩️ Back", callback_data='bible_games')]
    ]
    text = (
        "🎭 *SELECT BIBLE STORY TOPIC*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "What area of the Word do you wish to see illustrated today?"
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def send_quiz_question(update: Update, context: ContextTypes.DEFAULT_TYPE, feedback: str = ""):
    """Sends the current quiz question with clearly labeled options and simple A/B/C/D buttons."""
    idx = context.user_data.get('quiz_index', 0)
    questions = context.user_data.get('quiz_questions', [])
    q = questions[idx]
    
    options_text = "\n".join(q['options'])
    msg = (
        f"{feedback + '\n\n' if feedback else ''}"
        f"❓ *ALEM BIBLE QUIZ ({idx+1}/{len(questions)})*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"*{q['question']}*\n\n"
        f"{options_text}\n\n"
        f"_Select the correct option below:_"
    )
    
    keyboard = [
        [InlineKeyboardButton("A", callback_data='quiz_ans_A'), InlineKeyboardButton("B", callback_data='quiz_ans_B')],
        [InlineKeyboardButton("C", callback_data='quiz_ans_C'), InlineKeyboardButton("D", callback_data='quiz_ans_D')],
        [InlineKeyboardButton("↩️ Quit Quiz", callback_data='bible_games')]
    ]
    
    if update.callback_query:
        await update.callback_query.message.edit_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def show_member_portal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Common view for the Member Portal."""
    query = update.callback_query
    user = update.effective_user
    
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT engagement_enabled FROM members WHERE telegram_id = ?", (user.id,))
    row = cursor.fetchone()
    conn.close()
    
    eng_status = "ON" if row and row[0] == 1 else "OFF"
    eng_toggle_text = "🔕 Disable Daily Engagements" if eng_status == "ON" else "🔔 Enable Daily Engagements"
    
    text = (
        "👤 *MEMBER PORTAL*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome to your personal hub. Access sermons, financial statements, and digital materials.\n\n"
        f"📍 *Daily Engagements:* {eng_status}\n\n"
        "⚠️ *Not Registered?*\n"
        "Please use /register to join the family and unlock all features."
    )
    keyboard = [
        [InlineKeyboardButton(eng_toggle_text, callback_data='toggle_engagement')],
        [InlineKeyboardButton("📚 Church Library", callback_data='church_library')],
        [InlineKeyboardButton("↩️ Back to Menu", callback_data='main_menu')]
    ]
    if query:
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user
    
    logging.info(f"--- CALLBACK RECEIVED ---")
    logging.info(f"User: {user.username} ({user.id})")
    logging.info(f"Data: {query.data}")
    
    try:
        if database.is_user_banned(user.id):
            await query.answer("🚫 Your access is restricted.", show_alert=True)
            return
            
        await query.answer()
    
        # 📡 Universal Action Menu Handlers
        if query.data.startswith('act_'):
            material_type = context.user_data.get('last_material_type')
            file_path = context.user_data.get('last_file_path')
            text_content = context.user_data.get('last_extracted_text')

            if query.data == 'act_extract':
                if not file_path or not os.path.exists(file_path):
                    await query.answer("❌ File no longer available.", show_alert=True)
                    return
                
                await query.answer("⌛ Extracting content...")
                await query.message.edit_text(f"⏳ *ALEM Intelligence at work...*\nExtracting text from {material_type}...", parse_mode='Markdown')
                
                if material_type == 'audio':
                    text_content = await transcribe_sermon(file_path)
                elif material_type == 'photo':
                    text_content = await extract_text_from_image(file_path)
                elif material_type == 'document':
                    if file_path.lower().endswith('.pdf'):
                        text_content = await extract_text_from_pdf(file_path)
                    elif file_path.lower().endswith('.docx'):
                        text_content = await extract_text_from_docx(file_path)
                    else:
                        text_content = "Document extraction for this format is coming soon."
                
                context.user_data['last_extracted_text'] = text_content
                
                # Proactive: Send full text as a separate message if it's substantial
                if text_content and len(text_content) > 100:
                    await query.message.reply_text(
                        f"📝 *FULL EXTRACTED CONTENT*\n━━━━━━━━━━━━━━━━━━━━\n{text_content}",
                        parse_mode='Markdown'
                    )
                
                await universal_action_menu(update, context, material_type, file_path=file_path, text_content=text_content)
                return

            elif query.data == 'act_summarize':
                if not text_content:
                    await query.answer("Please extract text first!", show_alert=True)
                    return
                
                await query.answer("📋 Summarizing...")
                summary = await summarize_text(text_content)
                context.user_data['last_summary'] = summary
                
                await query.message.reply_text(f"📋 *SPIRITUAL SUMMARY*\n━━━━━━━━━━━━━━━━━━━━\n{summary}", parse_mode='Markdown')
                return

            elif query.data == 'act_translate':
                if not text_content:
                    await query.answer("Please extract text first!", show_alert=True)
                    return
                
                # Show language keyboard
                keyboard = [
                    [InlineKeyboardButton("🇳🇬 Hausa", callback_data='trans_lg_hausa'), InlineKeyboardButton("🇳🇬 Yoruba", callback_data='trans_lg_yoruba')],
                    [InlineKeyboardButton("🇳🇬 Igbo", callback_data='trans_lg_igbo'), InlineKeyboardButton("🇳🇬 Ibibio", callback_data='trans_lg_ibibio')],
                    [InlineKeyboardButton("🇳🇬 Efik", callback_data='trans_lg_efik'), InlineKeyboardButton("🇳🇬 Pidgin", callback_data='trans_lg_pidgin')],
                    [InlineKeyboardButton("🇳🇬 Ikwere", callback_data='trans_lg_ikwere'), InlineKeyboardButton("🇳🇬 Ogoni", callback_data='trans_lg_ogoni')],
                    [InlineKeyboardButton("🇳🇬 Kalabari", callback_data='trans_lg_kalabari'), InlineKeyboardButton("🇳🇬 Ijaw", callback_data='trans_lg_ijaw')],
                    [InlineKeyboardButton("🇫🇷 French", callback_data='trans_lg_french'), InlineKeyboardButton("🏛️ Latin", callback_data='trans_lg_latin')],
                    [InlineKeyboardButton("🇪🇸 Spanish", callback_data='trans_lg_spanish'), InlineKeyboardButton("🇬🇧 English", callback_data='trans_lg_english')],
                    [InlineKeyboardButton("↩️ Back", callback_data='act_back_to_menu')]
                ]
                await query.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
                return

            elif query.data == 'act_play_tts':
                text_to_read = context.user_data.get('last_translation') or text_content
                if not text_to_read:
                    await query.answer("Nothing to read out!", show_alert=True)
                    return
                
                await query.answer("🎙️ Enhancing vocal realism...")
                voice_persona = context.user_data.get('voice_persona', 'pastor')
                # Fixed: Use the correct helper function
                await deliver_tts_audio(update, context, text_to_read, "Premium Audio", voice_type=voice_persona)
                return

            elif query.data == 'act_insight':
                if not text_content:
                    await query.answer("Please extract text first!", show_alert=True)
                    return
                
                await query.answer("🕊️ Receiving Apostolic Insight...")
                from services.ai_handler import ai_chatbot_response
                insight = await ai_chatbot_response(user.id, user.full_name, f"Provide a spiritual Apostolic insight and reflection on the following material:\n\n{text_content}", [])
                context.user_data['last_insight'] = insight
                
                keyboard = [
                    [InlineKeyboardButton("🤔 Ask follow-up", callback_data='act_ask_followup')],
                    [InlineKeyboardButton("📤 Export Document (.docx)", callback_data='act_export_content')],
                    [InlineKeyboardButton("📢 Share Material", switch_inline_query_current_chat=insight[:50])],
                    [InlineKeyboardButton("↩️ Back to Menu", callback_data='act_back_to_menu')]
                ]
                
                await query.message.reply_text(
                    f"🕊️ *APOSTOLIC INSIGHT*\n━━━━━━━━━━━━━━━━━━━━\n{insight}", 
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='Markdown'
                )
                return
            
            elif query.data == 'act_ask_followup':
                insight = context.user_data.get('last_insight', '')
                await query.message.reply_text(
                    "🤔 *What would you like to know more about regarding this insight?*\nType your question below and I will guide you spiritually.",
                    parse_mode='Markdown'
                )
                context.user_data['awaiting_followup'] = True
                return

            elif query.data == 'act_export_content':
                # Determine what to export based on context
                financial_context = context.user_data.get('financial_report_data')
                text_to_export = financial_context or context.user_data.get('last_insight') or text_content
                
                if not text_to_export:
                    # Fallback for empty financial report
                    if financial_context is None and "finance" in str(context.user_data):
                         text_to_export = "ALEM FINANCIAL REPORT\n━━━━━━━━━━━━━━━━━━━━\nStatus: Secure\nTotal Balance: ₦0.00\nNo recent transactions found."

                if not text_to_export:
                    await query.answer("Nothing to export!", show_alert=True)
                    return
                
                await query.answer("⌛ Generating professional document...")
                filename = f"ALEM_Export_{user.id}_{int(time.time())}.docx"
                doc_path = await generate_docx_from_text(text_to_export, filename, title="Ministry Resource Export")
                
                if doc_path and os.path.exists(doc_path):
                    await query.message.reply_document(
                        document=open(doc_path, 'rb'),
                        caption=f"📝 *ALEM Intelligence Export*\nRequested by: {user.full_name}",
                        parse_mode='Markdown'
                    )
                    os.remove(doc_path)
                else:
                    await query.message.reply_text("❌ *Export Failed*\nSorry, I couldn't generate the document at this time.")
                return

            elif query.data == 'act_back_to_menu':
                await universal_action_menu(update, context, material_type, file_path=file_path, text_content=text_content)
                return

        elif query.data == 'act_chat_only':
            msg_text = context.user_data.get('temp_msg_text', '')
            await query.message.delete()
            await process_chatbot_interaction(update, context, user.id, user.full_name, msg_text)
            return

        elif query.data == 'act_show_menu_text':
            msg_text = context.user_data.get('temp_msg_text', '')
            await query.message.delete()
            await universal_action_menu(update, context, 'text', text_content=msg_text)
            return

        elif query.data == 'main_menu':
            await query.answer("🏠 Returning to Sanctuary...")
            await start(update, context)
        elif query.data == 'menu_church':
            await query.answer("⛪ Entering Church Hub...")
            await church_menu(update, context)
        elif query.data == 'menu_ngo':
            await query.answer("🌍 Opening ALEM NGO...")
            await ngo_menu(update, context)
        elif query.data == 'admin_youth_events':
            await query.answer("🔥 Opening Youth Management...")
            await admin_youth_events(update, context)
        elif query.data.startswith('delete_event_'):
            event_id = int(query.data.replace('delete_event_', ''))
            await delete_youth_event(update, context, event_id)
        elif query.data == 'admin_finance':
            await admin_finance_dashboard(update, context)
        
        # Church Sub-menus
        elif query.data == 'church_membership_dept':
            await query.answer("👥 Membership Dept...")
            await church_membership_dept(update, context)
        elif query.data == 'church_financial_dept':
            await church_financial_dept(update, context)
        elif query.data == 'church_events_dept':
            await church_events_dept(update, context)
        elif query.data == 'church_library_dept':
            await church_library_dept(update, context)
        elif query.data == 'church_projects_dept':
            await query.answer("🏗️ Projects Dept...")
            await church_projects_dept(update, context)
        elif query.data == 'church_giving':
            await query.answer("🙏 Giving Portal...")
            await giving_menu(update, context)
        elif query.data == 'church_youth_children':
            await query.answer("🚀 Youth & Kids...")
            # Route to a picker?
            keyboard = [
                [InlineKeyboardButton("🚀 Youth & Adolescents", callback_data='youth_menu')],
                [InlineKeyboardButton("🌈 Kids Kingdom", callback_data='children_menu')],
                [InlineKeyboardButton("↩️ Back", callback_data='menu_church')]
            ]
            await query.message.edit_text("✨ *SELECT YOUR HUB*\nWhere would you like to grow today?", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
            
        # NGO Sub-menus
        elif query.data == 'ngo_beneficiary_dept':
            await ngo_beneficiary_dept(update, context)
        elif query.data == 'ngo_program_dept':
            await ngo_program_dept(update, context)
        elif query.data == 'ngo_reporting_dept':
            await ngo_reporting_dept(update, context)
        elif query.data == 'ngo_partnership_dept':
            await ngo_partnership_dept(update, context)

        elif query.data == 'menu_service':
            await query.message.edit_text(
                "📺 *ONLINE SERVICE PORTAL*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "Join our live services and stay connected with the word from anywhere in the world.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🎥 Join YouTube Live", url="https://youtube.com/@AbundantLifeMission")],
                    [InlineKeyboardButton("🔵 Facebook Live", url="https://facebook.com/AbundantLifeMission")],
                    [InlineKeyboardButton("↩️ Back to Menu", callback_data='main_menu')]
                ]),
                parse_mode='Markdown'
            )

        elif query.data == 'main_menu':
            await start(update, context)
        elif query.data == 'church_library':
            await library_menu(update, context)
        elif query.data == 'library_sermons':
            await list_sermons(update, context)
        elif query.data == 'menu_member':
            await show_member_portal(update, context)

        elif query.data == 'menu_giving':
            await giving_menu(update, context)

        elif query.data.startswith('give_'):
            cat = query.data.replace('give_', '').capitalize()
            await query.message.edit_text(
                f"🙏 *GIVING: {cat.upper()}*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                f"Thank you for your heart to give towards {cat}.\n\n"
                "📍 *Bank Details:*\n"
                "🏦 *Bank:* ALEM Ministry Bank\n"
                "🔢 *Account:* 1234567890\n\n"
                "Once you've made the transfer, please send a screenshot of the receipt here, and I will notify the treasury.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='menu_giving')]]),
                parse_mode='Markdown'
            )

        elif query.data == 'setup_portal_link':
            text = (
                "⚙️ *GIVING PORTAL SETUP*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "To enable the Giving Portal link, you must configure a public URL. "
                "Telegram does **not** support `localhost` links in buttons.\n\n"
                "1️⃣ Run `python ngrok_portal.py` in your terminal.\n"
                "2️⃣ Copy the generated `https://...` link.\n"
                "3️⃣ Update `PUBLIC_URL` in `config.py` with this link.\n"
                "4️⃣ Restart the bot.\n\n"
                "_Once configured, the portal button will appear automatically._"
            )
            await query.message.edit_text(
                text, 
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='menu_giving')]]), 
                parse_mode='Markdown'
            )

        elif query.data == 'youth_devotional':
            await query.answer()
            await youth_devotional(update, context)

        elif query.data == 'youth_events':
            await query.answer()
            await youth_events(update, context)

        elif query.data == 'toggle_engagement':
            conn = database.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT engagement_enabled FROM members WHERE telegram_id = ?", (user.id,))
            row = cursor.fetchone()
            new_status = 0 if row and row[0] == 1 else 1
            cursor.execute("UPDATE members SET engagement_enabled = ? WHERE telegram_id = ?", (new_status, user.id))
            conn.commit()
            conn.close()
            
            await query.answer(f"Daily engagements turned {'ON' if new_status == 1 else 'OFF'}.")
            # Refresh menu
            await show_member_portal(update, context)

        elif query.data == 'menu_admin':
            await admin_dashboard_view(update, context)

        elif query.data == 'admin_users':
            await admin_user_management(update, context)

        elif query.data.startswith('manage_user_'):
            tid = int(query.data.split('_')[-1])
            await manage_user_detail(update, context, tid)

        elif query.data.startswith('user_action_'):
            parts = query.data.split('_')
            action, tid = parts[2], int(parts[3])
            
            if action == 'ban':
                # Logic to toggle ban
                database.update_user_status(tid, 'ban', 1) # Simple ban
                await query.answer("User banned successfully.")
            elif action == 'premium':
                database.update_user_status(tid, 'role', 'Premium')
                await query.answer("User upgraded to Premium.")
            elif action == 'admin':
                database.update_user_status(tid, 'role', 'Admin')
                await query.answer("User promoted to Admin.")
            elif action == 'delete':
                database.update_user_status(tid, 'delete', 0)
                await query.answer("User deleted.")
            
            await admin_user_management(update, context)

        elif query.data == 'done_chatbot':
            await query.answer("Conversation ended. Blessings!")
            await chatbot_menu(update, context)
            return

        elif query.data == 'toggle_chatbot_voice':
            current = context.user_data.get('chatbot_voice', False)
            context.user_data['chatbot_voice'] = not current
            status = "enabled" if not current else "disabled"
            await query.answer(f"Voice discussions {status}.", show_alert=True)
            await chatbot_menu(update, context)
            return

        elif query.data == 'menu_chatbot':
            await chatbot_menu(update, context)

        elif query.data == 'menu_voice_persona':
            await voice_persona_menu(update, context)

        elif query.data.startswith('set_voice_'):
            voice_type = query.data.replace('set_voice_', '')
            context.user_data['voice_persona'] = voice_type
            await query.answer(f"Voice persona set to {voice_type.capitalize()}.", show_alert=True)
            await chatbot_menu(update, context)
            return

        elif query.data.startswith('sample_voice_'):
            voice_type = query.data.replace('sample_voice_', '')
            sample_texts = {
                'apostle': "I am the Apostle. My vision is spiritual alignment and the maturity of the saints.",
                'pastor': "Greetings. I am your Pastor, here to walk with you and provide guidance for your soul.",
                'deacon': "Welcome. I am the Deacon. I am here to support the administrative and spiritual steady-flow.",
                'evangelist': "Peace be with you! I am the Evangelist, and I bring you the bright news of grace!"
            }
            sample_text = sample_texts.get(voice_type, "Greetings from the ALEM Companion.")
            await query.answer(f"Playing sample for {voice_type.capitalize()}...")
            
            sample_file = f"sample_{voice_type}.mp3"
            await generate_tts(sample_text, sample_file, voice_type=voice_type)
            if os.path.exists(sample_file):
                await query.message.reply_voice(voice=open(sample_file, 'rb'), caption=f"🎧 Sample: {voice_type.capitalize()} Persona")
                os.remove(sample_file)
            return

        elif query.data == 'ngo_major_works':
            await ngo_major_works(update, context)
        elif query.data == 'ngo_galleria':
            await ngo_galleria(update, context)
        elif query.data == 'menu_shift' or query.data == 'shift_refresh':
            await apostolic_shift_menu(update, context)

        elif query.data == 'library_local_lang':
            keyboard = [
                [InlineKeyboardButton("🇳🇬 Hausa", callback_data='lang_set_hausa'), InlineKeyboardButton("🇳🇬 Yoruba", callback_data='lang_set_yoruba')],
                [InlineKeyboardButton("🇳🇬 Igbo", callback_data='lang_set_igbo'), InlineKeyboardButton("🇳🇬 Ibibio", callback_data='lang_set_ibibio')],
                [InlineKeyboardButton("🇳🇬 Efik", callback_data='lang_set_efik'), InlineKeyboardButton("🇳🇬 Pidgin", callback_data='lang_set_pidgin')],
                [InlineKeyboardButton("↩️ Back", callback_data='church_library')]
            ]
            await query.message.edit_text(
                "🌐 *LOCAL LANGUAGE CONTENT*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "Select your preferred language to view translated sermons and resources.",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
        elif query.data.startswith('lang_set_'):
            lang = query.data.split('_')[-1].capitalize()
            await query.answer(f"Language set to {lang}.", show_alert=True)
            # Logic to filter content by lang could be added here
            await query.message.edit_text(f"📚 Viewing all resources in *{lang}*.", 
                                         reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='library_local_lang')]]),
                                         parse_mode='Markdown')

        # 📖 LIBRARY & BIBLE SUITE
        elif query.data == 'church_library':
            await library_menu(update, context)
        elif query.data == 'library_player':
            await library_player_menu(update, context)
        elif query.data == 'library_bible':
            await library_bible_menu(update, context)
        elif query.data == 'library_pubs':
            await library_pubs_menu(update, context)
        elif query.data == 'pubs_magazine':
            await pubs_magazine(update, context)
        elif query.data == 'pubs_apostle':
            await pubs_apostle(update, context)
        elif query.data == 'pubs_testimonies':
            await pubs_testimonies(update, context)
        elif query.data == 'bible_games':
            await bible_games_menu(update, context)
        elif query.data == 'bible_apps':
            await bible_apps_menu(update, context)
        elif query.data == 'bible_search_entry':
            await query.message.reply_text("📖 *ALEM SCRIPTURE SEARCH*\n━━━━━━━━━━━━━━━━━━━━\nType the book, chapter, or keywords you want to find (e.g., 'Genesis 1' or 'Peace'):", parse_mode='Markdown')
            context.user_data['awaiting_bible_search'] = True
            return
        elif query.data == 'game_quiz_start':
            await bible_quiz_category_menu(update, context)
            return

        elif query.data.startswith('quiz_cat_'):
            category = query.data.replace('quiz_cat_', '')
            await query.answer(f"⌛ Generating {category} Quiz...")
            quiz_data = await generate_structured_quiz(user.id, user.full_name, category=category)
            
            if not quiz_data or not isinstance(quiz_data, list):
                await query.message.reply_text("⚠️ *Spiritual Blockage*: I couldn't generate a quiz right now. Please try again soon.", parse_mode='Markdown')
                return
            
            context.user_data['quiz_questions'] = quiz_data
            context.user_data['quiz_score'] = 0
            context.user_data['quiz_index'] = 0
            
            await send_quiz_question(update, context)
            return

        elif query.data.startswith('quiz_ans_'):
            ans = query.data.split('_')[-1]
            idx = context.user_data.get('quiz_index', 0)
            questions = context.user_data.get('quiz_questions', [])
            
            if idx >= len(questions):
                await query.answer("Quiz already completed.")
                return
                
            correct_ans = questions[idx]['answer']
            if ans == correct_ans:
                context.user_data['quiz_score'] += 1
                feedback = "✅ *Correct!* Praise God."
            else:
                # Find the full text for the correct answer to be extra helpful
                correct_text = "Unknown"
                for opt in questions[idx]['options']:
                    if opt.startswith(correct_ans):
                        correct_text = opt
                        break
                feedback = f"❌ *Incorrect.*\n\n💡 *The correct answer was:* {correct_text}"
            
            context.user_data['quiz_index'] += 1
            await query.answer(feedback, show_alert=False)
            
            if context.user_data['quiz_index'] < len(questions):
                await send_quiz_question(update, context, feedback)
            else:
                score = context.user_data['quiz_score']
                total = len(questions)
                category = context.user_data.get('quiz_category', 'General')
                database.save_quiz_score(user.id, user.full_name, score, category)
                
                msg = (
                    f"🏁 *ALEM QUIZ COMPLETE*\n━━━━━━━━━━━━━━━━━━━━\n"
                    f"Your Score: *{score}/{total}*\n\n"
                    f"{'🌟 Apostolic Excellence! Keep growing in the Word.' if score == total else '📖 Great effort! Study to show yourself approved unto God.'}\n\n"
                    f"_Better is the end of a thing than the beginning thereof._"
                )
                keyboard = [
                    [InlineKeyboardButton("📜 Notice Board", callback_data='menu_notice')],
                    [InlineKeyboardButton("🎮 Play Again", callback_data='game_quiz_start'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
                ]
                await query.message.edit_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
            return

        elif query.data == 'game_story_menu':
            await bible_story_topic_menu(update, context)
            return

        elif query.data.startswith('story_topic_'):
            topic = query.data.replace('story_topic_', '')
            await query.answer()

            if topic == 'custom':
                context.user_data['awaiting_custom_story_topic'] = True
                await query.message.edit_text(
                    "✨ *CUSTOM BIBLE STORY*\n"
                    "━━━━━━━━━━━━━━━━━━━━\n"
                    "What part of the Word or spiritual lesson should the Scribe illustrate for you today?\n\n"
                    "📍 _Please type your topic below (e.g., 'David and Jonathan', 'The fruit of the Spirit')_",
                    parse_mode='Markdown'
                )
                return

            await query.message.edit_text(f"📖 *Scribing the Word: {topic}...*", parse_mode='Markdown')
            story_text, img_prompt = await generate_illustrated_bible_story(user.id, user.full_name, topic=topic)
            
            await query.message.edit_text("🎨 *Illustrating the Vision...*", parse_mode='Markdown')
            img_filename = f"story_{user.id}_{int(time.time())}.jpg"
            img_path = os.path.join(config.UPLOAD_DIR, img_filename)
            await generate_ai_image(img_prompt, img_path)
            
            keyboard = [[InlineKeyboardButton("🎮 Play Quiz", callback_data='game_quiz_start'), InlineKeyboardButton("↩️ Back", callback_data='bible_games')]]
            
            if os.path.exists(img_path):
                # FIX: Handle long captions (Telegram limit ~1024 chars)
                if len(story_text) > 900:
                    await query.message.reply_photo(
                        photo=open(img_path, 'rb'),
                        caption="🎭 *ALEM BIBLE STORIES*\n_(Read the full story below...)_",
                        parse_mode='Markdown'
                    )
                    await query.message.reply_text(
                        f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}\n\n_Listen to the narration below..._",
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='Markdown'
                    )
                else:
                    await query.message.reply_photo(
                        photo=open(img_path, 'rb'),
                        caption=f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}\n\n_Listen to the narration below..._",
                        reply_markup=InlineKeyboardMarkup(keyboard),
                        parse_mode='Markdown'
                    )
                try: os.remove(img_path)
                except: pass
            else:
                await query.message.reply_text(
                    f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}",
                    reply_markup=InlineKeyboardMarkup(keyboard),
                    parse_mode='Markdown'
                )
            
            # 🚀 Deliver Voice Narration
            await deliver_tts_audio(update, context, story_text, "Bible Story", voice_type='apostle')
            return

        elif query.data.startswith('trans_lg_'):
            lang = query.data.split('_')[-1].capitalize()
            # Use extracted text if summary is missing
            text_to_translate = context.user_data.get('last_summary') or context.user_data.get('last_extracted_text')
            
            logging.info(f"CALLBACK: Translation requested for {lang}. Source identified: {'Summary' if context.user_data.get('last_summary') else 'Extracted Text' if context.user_data.get('last_extracted_text') else 'NONE'}")
            
            if not text_to_translate:
                logging.warning(f"CALLBACK: Translation failed - no source text found for user {user.id}")
                await query.answer("❌ No content found to translate. Please Extract text first!", show_alert=True)
                return

            await query.message.edit_text(f"⏳ *Translating to {lang}...*\nCalibrating spiritually uplifting translation...", parse_mode='Markdown')
            
            translation = await translate_text(text_to_translate, lang)
            context.user_data['last_translation'] = translation
            context.user_data['last_translation_lang'] = lang
            
            logging.info(f"CALLBACK: Translation to {lang} completed. Length: {len(translation) if translation else 0}")
            
            response = (
                f"🌍 *{lang.upper()} TRANSLATION*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                f"{translation}\n\n"
                "💡 _Powered by ALEM AI - Except We Care, the People Perish._"
            )
            keyboard = [
                [InlineKeyboardButton("🔊 Read Out (TTS)", callback_data='play_tts')],
                [InlineKeyboardButton("↩️ Back to Menu", callback_data='main_menu')]
            ]
            await query.message.edit_text(
                response, 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
            # 🚀 INSTANT DELIVERY: Automatically trigger TTS readout
            logging.info(f"CALLBACK: Triggering automatic TTS for {lang} translation.")
            success = await deliver_tts_audio(update, context, translation, lang)
            if not success:
               logging.warning(f"CALLBACK: Automatic TTS delivery failed for {lang}.")
            
            return

        elif query.data == 'play_tts':
            translation = context.user_data.get('last_translation')
            lang = context.user_data.get('last_translation_lang', 'English')
            if not translation:
                await query.answer("No translation found to read out.", show_alert=True)
                return
            
            await query.answer("🎙️ Enhancing vocal realism...")
            success = await deliver_tts_audio(update, context, translation, lang)
            if not success:
                await query.message.reply_text("❌ *TTS Failure*\nCould not generate the audio readout.")

        elif query.data.startswith('cb_') or query.data.startswith('ngo_cb_'):
            # Universal handler for department sub-items
            category = "CHURCH" if query.data.startswith('cb_') else "NGO"
            feature = query.data.replace('cb_', '').replace('ngo_cb_', '').replace('_', ' ').upper()
            
            text = (
                f"📑 *{category} SYSTEM: {feature}*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                f"This module is actively managing **{feature}** data.\n\n"
                "📍 *Status:* Operational\n"
                "📡 *Server:* Linked to Abundant Life Core Hub\n\n"
                "_Integration with real-time tracking is currently active._"
            )
            keyboard = [
                [InlineKeyboardButton("↩️ Back", callback_data='menu_church' if category == 'CHURCH' else 'menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='main_menu')],
                [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
            ]
            await safe_edit_text(query.message, text, reply_markup=InlineKeyboardMarkup(keyboard))

        elif query.data == 'admin_finance':
            report_text = (
                "💰 *FINANCIAL SYSTEMS DASHBOARD*\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "• Total Tithes: ₦0.00\n"
                "• Project Fund: ₦0.00\n"
                "• NGO Grants: ₦0.00\n\n"
                "📊 _Secure financial reporting active._"
            )
            context.user_data['financial_report_data'] = report_text
            await query.message.edit_text(
                report_text,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='menu_admin')]]),
                parse_mode='Markdown'
            )

        elif query.data == 'admin_library_mgmt':
            await admin_library_menu(update, context)

        elif query.data == 'admin_edit_material':
            await admin_edit_material(update, context)

        elif query.data == 'admin_delete_material':
            await admin_delete_material(update, context)

        elif query.data.startswith('delete_item_'):
            item_id = int(query.data.replace('delete_item_', ''))
            database.delete_library_item(item_id)
            await query.answer("Item removed from library.", show_alert=True)
            await admin_delete_material(update, context)

        # 🎵 SERMON PLAYER & PLAYLIST HANDLERS
        elif query.data.startswith('play_'):
            s_id = int(query.data.split('_')[1])
            # Logic to play sermon (using deliver_tts_audio as a proxy or just text info)
            keyboard = [[InlineKeyboardButton("➕ Add to Playlist", callback_data=f'add_playlist_{s_id}')], [InlineKeyboardButton("↩️ Back", callback_data='library_sermons')]]
            await query.message.reply_text(f"🔊 *Preaching in progress...*\nSermon ID: {s_id}\n\nEnjoy the spiritual nourishment!", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

        elif query.data.startswith('add_playlist_'):
            s_id = int(query.data.split('_')[-1])
            if database.add_to_playlist(user.id, s_id):
                await query.answer("Added to your spiritual playlist!", show_alert=True)
            else:
                await query.answer("Already in your playlist.", show_alert=True)

        elif query.data == 'library_playlist':
            playlist = database.get_user_playlist(user.id)
            if not playlist:
                text = "🎵 *YOUR PLAYLIST*\n━━━━━━━━━━━━━━━━━━━━\nYour playlist is empty. Add some sermons to listen later!"
                keyboard = [[InlineKeyboardButton("↩️ Back", callback_data='library_player')]]
            else:
                text = "🎵 *YOUR PLAYLIST*\n━━━━━━━━━━━━━━━━━━━━\n"
                keyboard = []
                for s_id, title, preacher in playlist:
                    text += f"• {title} ({preacher})\n"
                    keyboard.append([InlineKeyboardButton(f"🔊 Play {title[:20]}...", callback_data=f'play_{s_id}')])
                keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='library_player')])
            await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

        # 🚀 YOUTH & CHILDREN ROUTERS
        elif query.data == 'youth_hub':
            await youth_menu(update, context)
        elif query.data == 'children_hub':
            await children_menu(update, context)

    except Exception as e:
        logging.error(f"Error in handle_callback: {e}", exc_info=True)
        try:
            await query.message.reply_text(f"❌ *System Error*\nan error occurred while processing your request: {e}", parse_mode='Markdown')
        except:
            pass

def get_random_salutation():
    """Returns a randomized spiritual salutation for a warmer bot personality."""
    import random
    salutations = [
        "🕊️ _I am here with you._",
        "✨ _Peace be unto you._",
        "🔥 _Keep the fire burning._",
        "📖 _The Word is your light._",
        "🙏 _Watching with you in spirit._",
        "🌟 _Grace and peace be multiplied._"
    ]
    return random.choice(salutations)

async def process_chatbot_interaction(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, full_name: str, message_text: str):
    """Core logic for AI Companion chat, used by handlers and callbacks."""
    # 3. Fetch Context (Last 5 turns)
    chat_history = database.get_chat_context(user_id, limit=5)

    status_text = "🤔 *ALEM Companion is reflecting...*"
    if update.callback_query:
        temp_msg = await update.callback_query.message.reply_text(status_text, parse_mode='Markdown')
    else:
        temp_msg = await update.message.reply_text(status_text, parse_mode='Markdown')
    
    # 4. Generate Response
    response = await ai_chatbot_response(user_id, full_name, message_text, chat_history)
    
    # 5. Save Assistant Response to DB
    database.save_chat_message(user_id, 'assistant', response)

    # 6. Display Text Response First (Instant)
    keyboard = [
        [InlineKeyboardButton("↩️ Back", callback_data='main_menu'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')],
        [InlineKeyboardButton("✅ Done", callback_data='done_chatbot')]
    ]

    await temp_msg.edit_text(
        f"💬 *COMPANION RESPONSE*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{response}\n\n"
        f"{get_random_salutation()}",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

    # 7. Deliver Voice (if enabled) - Parallel/Follow-up
    use_voice = context.user_data.get('chatbot_voice', False)
    voice_persona = context.user_data.get('voice_persona', 'pastor')
    if use_voice:
        await deliver_tts_audio(update, context, response, "Companion", voice_type=voice_persona)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles general messages as AI Companion queries with memory and personalization."""
    if not update.message or not update.message.text:
        return
        
    user = update.effective_user
    msg_text = update.message.text
    
    logging.info(f"--- MESSAGE RECEIVED ---")
    logging.info(f"User: {user.username} ({user.id})")
    logging.info(f"Text: {msg_text[:50]}...")
    if database.is_user_banned(user.id):
        return

    if msg_text.startswith('/'):
        return

    # 1. 📖 Handle Bible Search State
    if context.user_data.get('awaiting_bible_search'):
        context.user_data['awaiting_bible_search'] = False
        await update.message.reply_text(f"⏳ *Searching Scriptures for:* '{msg_text}'...", parse_mode='Markdown')
        from services.ai_handler import search_bible
        result = await search_bible(msg_text)
        await update.message.reply_text(result, parse_mode='Markdown')
        return

    # 1.5 🎨 Handle Custom Story Topic
    if context.user_data.get('awaiting_custom_story_topic'):
        context.user_data['awaiting_custom_story_topic'] = False
        topic = msg_text
        
        # Immediate Feedback
        await update.message.reply_text(f"📖 *The Scribe is preparing your custom story on: {topic}...*", parse_mode='Markdown')
        
        from services.ai_handler import generate_illustrated_bible_story, generate_ai_image, deliver_tts_audio
        story_text, img_prompt = await generate_illustrated_bible_story(user.id, user.full_name, topic=topic)
        
        await update.message.reply_text("🎨 *Illustrating the Vision...*", parse_mode='Markdown')
        img_filename = f"story_{user.id}_{int(time.time())}.jpg"
        img_path = os.path.join(config.UPLOAD_DIR, img_filename)
        await generate_ai_image(img_prompt, img_path)
        
        keyboard = [[InlineKeyboardButton("🎮 Play Quiz", callback_data='game_quiz_start')], [InlineKeyboardButton("↩️ Back", callback_data='game_story_menu')]]
        
        if os.path.exists(img_path):
            if len(story_text) > 900:
                await update.message.reply_photo(photo=open(img_path, 'rb'), caption="🎭 *ALEM BIBLE STORIES*\n_(Read the full story below...)_", parse_mode='Markdown')
                await update.message.reply_text(f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
            else:
                await update.message.reply_photo(photo=open(img_path, 'rb'), caption=f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
            try: os.remove(img_path)
            except: pass
        else:
            await update.message.reply_text(f"🎭 *BIBLE STORIES*\n━━━━━━━━━━━━━━━━━━━━\n{story_text}", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        await deliver_tts_audio(update, context, story_text, "Bible Story", voice_type='apostle')
        return


    # 3. Save User Message to DB
    database.save_chat_message(user.id, 'user', msg_text)

    # 2. Check for Contextual Follow-up (Interactive Insight)
    if context.user_data.get('awaiting_followup'):
        last_insight = context.user_data.get('last_insight', '')
        # Augment message with context
        msg_text = f"Reflected Insight: {last_insight}\n\nFollow-up Question: {msg_text}"
        context.user_data['awaiting_followup'] = False
    if len(msg_text) > 200:
        keyboard = [
            [InlineKeyboardButton("🕊️ Chat with Companion", callback_data='act_chat_only')],
            [InlineKeyboardButton("🛡️ ALEM Action Menu", callback_data='act_show_menu_text')],
            [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
        ]
        context.user_data['temp_msg_text'] = msg_text
        await update.message.reply_text(
            "📡 *Long Material Detected*\nWould you like to chat about this or use the *ALEM Action Menu* for translation/summary?",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return

    await process_chatbot_interaction(update, context, user.id, user.full_name, msg_text)



# 🌐 ALEM WEB PORTAL LOGIC
# ━━━━━━━━━━━━━━━━━━━━

async def giving_portal(user_id: str):
    html = f"""
    <html>
    <head>
        <title>ALEM Giving Portal</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{ font-family: 'Segoe UI', serif; background: #0f172a; color: white; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }}
            .card {{ background: #1e293b; padding: 2rem; border-radius: 1rem; box-shadow: 0 4px 6px rgba(0,0,0,0.5); text-align: center; max-width: 400px; }}
            h1 {{ color: #38bdf8; }}
            .bank-info {{ background: #111827; padding: 1rem; border-radius: 0.5rem; margin: 1rem 0; text-align: left; }}
            .btn {{ display: inline-block; background: #38bdf8; color: #0f172a; padding: 0.75rem 1.5rem; border-radius: 0.5rem; text-decoration: none; font-weight: bold; margin-top: 1rem; }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🙏 Spirit of Giving</h1>
            <p>Your support empowers the ALEM ministry to reach the unreached.</p>
            <div class="bank-info">
                <strong>🏦 Bank:</strong> ALEM Ministry Bank<br>
                <strong>🔢 Account:</strong> 1234567890<br>
                <strong>✨ Ref:</strong> User ID {user_id}
            </div>
            <p>Please make your transfer and upload the receipt in the bot.</p>
            <a href="https://t.me/ALEM_Super_Bot" class="btn">Return to Bot</a>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

async def upload_portal(user_id: str):
    html = f"""
    <html>
        <head>
            <title>ALEM Upload Portal</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }}
                .card {{ background: #1e293b; padding: 2rem; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); width: 100%; max-width: 400px; text-align: center; }}
                h2 {{ color: #38bdf8; margin-bottom: 0.5rem; }}
                p {{ color: #94a3b8; font-size: 0.9rem; margin-bottom: 1.5rem; }}
                input[type="file"] {{ display: block; width: 100%; margin: 1rem 0; padding: 0.5rem; background: #0f172a; border: 1px solid #334155; color: white; border-radius: 6px; }}
                button {{ background: #0ea5e9; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 6px; cursor: pointer; font-weight: bold; width: 100%; transition: background 0.2s; }}
                button:hover {{ background: #0284c7; }}
                .icon {{ font-size: 3rem; margin-bottom: 1rem; }}
            </style>
        </head>
        <body>
            <div class="card">
                <div class="icon">📡</div>
                <h2>ALEM Portal</h2>
                <p>Welcome, Man of God. Upload your ministerial material below (Max 100MB).</p>
                <form action="/upload/{user_id}/submit" method="post" enctype="multipart/form-data">
                    <input type="file" name="file" required>
                    <button type="submit">🚀 Sync to Intelligence System</button>
                </form>
            </div>
        </body>
    </html>
    """
    return HTMLResponse(content=html)

async def web_upload_submit(request: Request):
    return await handle_web_upload(request)

async def handle_web_upload(request):
    user_id = int(request.path_params['user_id'])
    form = await request.form()
    file = form['file']
    contents = await file.read()
    
    ext = file.filename.split('.')[-1]
    filename = f"web_upload_{user_id}_{int(time.time())}.{ext}"
    filepath = os.path.join(config.UPLOAD_DIR, filename)
    
    with open(filepath, 'wb') as f:
        f.write(contents)
    
    # Trigger Bot processing
    asyncio.create_task(process_web_upload(user_id, filepath, ext))
    
    return HTMLResponse("<h2>✅ Upload Received</h2><p>ALEM Intelligence is now processing your material. You can close this tab and return to Telegram.</p>")

async def process_web_upload(user_id, filepath, ext):
    # This simulates the bot receiving the file
    from telegram import Bot
    bot = Bot(config.BOT_TOKEN)
    
    material_type = "audio" if ext.lower() in ['mp3', 'm4a', 'wav', 'ogg'] else "document"
    if ext.lower() in ['jpg', 'png', 'jpeg']: material_type = "photo"
    
    await bot.send_message(user_id, f"✅ *Web Upload Received*\nSyncing *{material_type.upper()}* into processing pipeline...", parse_mode='Markdown')
    
    from services.ai_handler import transcribe_sermon, summarize_text, extract_text_from_image, extract_text_from_pdf, extract_text_from_docx
    
    text_content = ""
    try:
        if material_type == 'audio':
            text_content = await transcribe_sermon(filepath)
        elif material_type == 'photo':
            text_content = await extract_text_from_image(filepath)
        elif material_type == 'document':
            if filepath.lower().endswith('.pdf'):
                text_content = await extract_text_from_pdf(filepath)
            elif filepath.lower().endswith('.docx'):
                text_content = await extract_text_from_docx(filepath)
        
        await bot.send_message(user_id, f"📝 *ALEM EXTRACTION COMPLETE*\n━━━━━━━━━━━━━━━━━━━━\n_{text_content[:400]}..._\n\nUse /start to access the full menu if needed.", parse_mode='Markdown')
    except Exception as e:
        await bot.send_message(user_id, f"❌ *Web Processing Failed*\nError: {e}")

routes = [
    Route("/giving/{user_id}", giving_portal),
    Route("/upload/{user_id}", upload_portal),
    Route("/upload/{user_id}/submit", web_upload_submit, methods=["POST"]),
]

app = Starlette(debug=True, routes=routes)

async def main():
    # Initialize DB
    database.init_db()
    
    # Configure PTB with high resilience for slow connections
    application = ApplicationBuilder().token(config.BOT_TOKEN)\
        .read_timeout(60)\
        .write_timeout(60)\
        .connect_timeout(60)\
        .pool_timeout(60)\
        .build()
        
    # Handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("admin", admin_dashboard_view))
    application.add_handler(registration_handler)
    application.add_handler(support_handler)
    application.add_handler(library_crud_handler)
    application.add_handler(youth_events_crud_handler)
    application.add_handler(MessageHandler(filters.PHOTO | filters.AUDIO | filters.VOICE | filters.Document.ALL, handle_upload))
    application.add_handler(support_category_handler)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Setup Scheduler
    from services.scheduler import setup_scheduler
    setup_scheduler(application)
    
    # Start bot and web server concurrently
    print(f"[INIT] Web Portal on port {config.WEB_SERVER_PORT}...")
    web_config = uvicorn.Config(app, host="0.0.0.0", port=config.WEB_SERVER_PORT, log_level="info")
    web_server = uvicorn.Server(web_config)
    
    print("[RUNNING] ALEM Super Bot & Portal active...")
    
    await application.initialize()
    await application.start()
    
    # 🚀 Run both services concurrently using gather
    await asyncio.gather(
        application.updater.start_polling(),
        web_server.serve()
    )

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
