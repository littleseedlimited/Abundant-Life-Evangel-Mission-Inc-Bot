from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters, CallbackQueryHandler, CommandHandler
import database
import config

# States
TITLE, CONTENT_TYPE, MEDIA_URL = range(3)
EVENT_TITLE, EVENT_DESC, EVENT_DATE, EVENT_TIME, EVENT_LOCATION = range(3, 8)

async def admin_library_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows the library management menu for admins."""
    keyboard = [
        [InlineKeyboardButton("➕ Add New Material", callback_data='admin_add_material')],
        [InlineKeyboardButton("📝 Edit Existing", callback_data='admin_edit_material')],
        [InlineKeyboardButton("❌ Delete Material", callback_data='admin_delete_material')],
        [InlineKeyboardButton("↩️ Back to Dashboard", callback_data='menu_admin')]
    ]
    await update.callback_query.message.edit_text(
        "📚 *LIBRARY MANAGEMENT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "As an admin, you can manage the digital library entries here.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def add_material_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.edit_text("Enter the *Title* of the new material:")
    return TITLE

async def get_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['new_material_title'] = update.message.text
    keyboard = [
        [InlineKeyboardButton("📰 Magazine", callback_data='type_Magazine'), InlineKeyboardButton("💎 Apostle Message", callback_data='type_Apostle Message')],
        [InlineKeyboardButton("🌟 Testimony", callback_data='type_Testimony'), InlineKeyboardButton("🔊 Sermon", callback_data='type_Sermon')],
        [InlineKeyboardButton("📝 Article", callback_data='type_Article'), InlineKeyboardButton("📘 Study", callback_data='type_Study')]
    ]
    await update.message.reply_text(
        "Select the *Content Type*:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
    return CONTENT_TYPE

async def get_content_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        content_type = query.data.replace('type_', '')
        context.user_data['new_material_type'] = content_type
        await query.message.edit_text(f"Type selected: *{content_type}*\nNow paste the *Media URL* (Cloudinary/S3 link) or type 'None':", parse_mode='Markdown')
    else:
        context.user_data['new_material_type'] = update.message.text
        await update.message.reply_text("Paste the *Media URL* (Cloudinary/S3 link) or type 'None':")
    return MEDIA_URL

async def get_media_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title = context.user_data['new_material_title']
    content_type = context.user_data['new_material_type']
    url = update.message.text
    
    # Save to logic
    database.add_library_entry(title, content_type, url)
    
    await update.message.reply_text(
        "✅ *Material Added Successfully*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"Title: {title}\n"
        f"Type: {content_type}\n\n"
        "The item is now live in the Digital Library.",
        parse_mode='Markdown'
    )
    return ConversationHandler.END

async def cancel_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Action cancelled.")
    return ConversationHandler.END

async def admin_user_management(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lists users with management options."""
    users = database.get_all_users()
    if not users:
        await update.callback_query.message.edit_text(
            "👥 *USER MANAGEMENT*\n━━━━━━━━━━━━━━━━━━━━\nNo registered users found.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='menu_admin')]]),
            parse_mode='Markdown'
        )
        return

    text = "👥 *USER MANAGEMENT*\n━━━━━━━━━━━━━━━━━━━━\nSelect a user to manage:\n\n"
    keyboard = []
    for user in users[:10]: # Limit for UI
        uid, tid, name, role, banned = user
        status = "🚫" if banned else "✅"
        keyboard.append([InlineKeyboardButton(f"{status} {name} ({role})", callback_data=f"manage_user_{tid}")])
    
    keyboard.append([InlineKeyboardButton("↩️ Back to Dashboard", callback_data='menu_admin')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def manage_user_detail(update: Update, context: ContextTypes.DEFAULT_TYPE, telegram_id: int):
    """Shows options for a specific user."""
    # In a real app, fetch single user detail
    keyboard = [
        [InlineKeyboardButton("🚫 Ban/Unban", callback_data=f"user_action_ban_{telegram_id}")],
        [InlineKeyboardButton("⭐ Upgrade to Premium", callback_data=f"user_action_premium_{telegram_id}")],
        [InlineKeyboardButton("🛡️ Make Admin", callback_data=f"user_action_admin_{telegram_id}")],
        [InlineKeyboardButton("🗑️ Delete Account", callback_data=f"user_action_delete_{telegram_id}")],
        [InlineKeyboardButton("↩️ Back to List", callback_data='admin_users')]
    ]
    await update.callback_query.message.edit_text(
        f"🛠️ *MANAGING USER: {telegram_id}*\n━━━━━━━━━━━━━━━━━━━━\nChoose an administrative action:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def admin_edit_material(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows list of items to edit."""
    items = database.get_all_library_items()
    if not items:
        await update.callback_query.message.edit_text(
            "📭 *NO MATERIALS FOUND*\n━━━━━━━━━━━━━━━━━━━━\nThere are no items in the library to edit.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='admin_library_mgmt')]]),
            parse_mode='Markdown'
        )
        return

    text = "📝 *EDIT MATERIAL*\n━━━━━━━━━━━━━━━━━━━━\nSelect an item to modify (Metadata only):"
    keyboard = []
    for i_id, title, ctype in items[:10]:
        keyboard.append([InlineKeyboardButton(f"📝 {title} ({ctype})", callback_data=f"edit_item_{i_id}")])
    
    keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='admin_library_mgmt')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def admin_delete_material(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows list of items to delete."""
    items = database.get_all_library_items()
    if not items:
        await update.callback_query.message.edit_text(
            "📭 *NO MATERIALS FOUND*\n━━━━━━━━━━━━━━━━━━━━\nThere are no items in the library to delete.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Back", callback_data='admin_library_mgmt')]]),
            parse_mode='Markdown'
        )
        return

    text = "❌ *DELETE MATERIAL*\n━━━━━━━━━━━━━━━━━━━━\nSelect an item to permanently remove:"
    keyboard = []
    for i_id, title, ctype in items[:10]: # Limit for UI
        keyboard.append([InlineKeyboardButton(f"🗑️ {title} ({ctype})", callback_data=f"delete_item_{i_id}")])
    
    keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='admin_library_mgmt')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def delete_youth_event(update: Update, context: ContextTypes.DEFAULT_TYPE, event_id: int):
    """Deletes a youth event."""
    database.delete_youth_event(event_id)
    await update.callback_query.answer("Event deleted successfully.")
    await admin_youth_events(update, context)

async def admin_youth_events(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lists youth events with management options."""
    events = database.get_all_youth_events()
    keyboard = [[InlineKeyboardButton("➕ Add New Event", callback_data='admin_add_event')]]
    
    if not events:
        text = "🔥 *YOUTH EVENT MANAGEMENT*\n━━━━━━━━━━━━━━━━━━━━\nNo events found. Let's create an encounter!"
    else:
        text = "🔥 *YOUTH EVENT MANAGEMENT*\n━━━━━━━━━━━━━━━━━━━━\nManage upcoming youth encounters:\n\n"
        for ev in events:
            e_id, title, desc, edate, etime, loc = ev
            text += f"📅 *{title}* ({edate})\n"
            keyboard.append([
                InlineKeyboardButton(f"🗑️ Delete {title}", callback_data=f"delete_event_{e_id}")
            ])
    
    keyboard.append([InlineKeyboardButton("↩️ Back to Dashboard", callback_data='menu_admin')])
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def add_event_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.message.edit_text("✨ *NEW YOUTH EVENT*\nEnter the **Title** of the event:", parse_mode='Markdown')
    return EVENT_TITLE

async def get_event_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['new_event_title'] = update.message.text
    await update.message.reply_text("📝 Enter a brief **Description** for the event:", parse_mode='Markdown')
    return EVENT_DESC

async def get_event_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['new_event_desc'] = update.message.text
    await update.message.reply_text("📅 Enter the **Date** (e.g., 'March 15, 2026'):", parse_mode='Markdown')
    return EVENT_DATE

async def get_event_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['new_event_date'] = update.message.text
    await update.message.reply_text("⏰ Enter the **Time** (e.g., '10:00 AM'):", parse_mode='Markdown')
    return EVENT_TIME

async def get_event_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['new_event_time'] = update.message.text
    await update.message.reply_text("📍 Enter the **Location** (e.g., 'NGO Hall' or 'Main Sanctuary'):", parse_mode='Markdown')
    return EVENT_LOCATION

async def get_event_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title = context.user_data['new_event_title']
    desc = context.user_data['new_event_desc']
    edate = context.user_data['new_event_date']
    etime = context.user_data['new_event_time']
    loc = update.message.text
    
    database.add_youth_event(title, desc, edate, etime, loc)
    
    await update.message.reply_text(
        "✅ *Youth Event Published Successfully!*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"🔥 *{title}*\n"
        f"📅 {edate} at {etime}\n"
        f"📍 {loc}\n\n"
        "The event is now visible in the Youth Hub.",
        parse_mode='Markdown'
    )
    return ConversationHandler.END

library_crud_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(add_material_start, pattern='^admin_add_material$')],
    states={
        TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_title)],
        CONTENT_TYPE: [
            CallbackQueryHandler(get_content_type, pattern='^type_'),
            MessageHandler(filters.TEXT & ~filters.COMMAND, get_content_type)
        ],
        MEDIA_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_media_url)],
    },
    fallbacks=[CommandHandler('cancel', cancel_admin)],
)

youth_events_crud_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(add_event_start, pattern='^admin_add_event$')],
    states={
        EVENT_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_event_title)],
        EVENT_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_event_desc)],
        EVENT_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_event_date)],
        EVENT_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_event_time)],
        EVENT_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_event_location)],
    },
    fallbacks=[CommandHandler('cancel', cancel_admin)],
)
