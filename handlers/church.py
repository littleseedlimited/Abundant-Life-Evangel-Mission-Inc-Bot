from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import config

async def church_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("👥 Membership Management", callback_data='church_membership_dept')],
        [InlineKeyboardButton("💰 Financial Systems", callback_data='church_financial_dept')],
        [InlineKeyboardButton("📅 Events & Activities", callback_data='church_events_dept')],
        [InlineKeyboardButton("📚 Digital Library", callback_data='church_library_dept')],
        [InlineKeyboardButton("🏗️ Church Projects", callback_data='church_projects_dept')],
        [InlineKeyboardButton("↩️ Back", callback_data='main_menu'), InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = (
        "📊 *CHURCH ADMIN DASHBOARD*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Select a core department to manage:"
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

async def church_membership_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📝 New Believers Registry", callback_data='cb_new_believers')],
        [InlineKeyboardButton("📇 Member Directory", callback_data='cb_directory')],
        [InlineKeyboardButton("🔄 Follow-up System", callback_data='cb_followup')],
        [InlineKeyboardButton("✅ Attendance Tracking", callback_data='cb_attendance')],
        [InlineKeyboardButton("🚀 YOUTH HUB", callback_data='youth_hub'), InlineKeyboardButton("🌈 CHILDREN HUB", callback_data='children_hub')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("➡️ Proceed", callback_data='church_financial_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "👥 *MEMBERSHIP MANAGEMENT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Administer church records and attendance.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def church_financial_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("💰 Tithe Tracking", callback_data='cb_tithe')],
        [InlineKeyboardButton("📊 Budget Allocation", callback_data='cb_budget')],
        [InlineKeyboardButton("💸 Expense Reports", callback_data='cb_expenses')],
        [InlineKeyboardButton("📝 Export to Word (.docx)", callback_data='act_export_content')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("➡️ Proceed", callback_data='church_events_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "💰 *FINANCIAL SYSTEMS*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Secure tracking of ministry finances and tithes.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def church_events_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📅 Church Calendar", callback_data='cb_calendar')],
        [InlineKeyboardButton("📢 Announcements", callback_data='cb_announcements')],
        [InlineKeyboardButton("🙋 Volunteers", callback_data='cb_volunteers')],
        [InlineKeyboardButton("📦 Resource Booking", callback_data='cb_resources')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("➡️ Proceed", callback_data='church_library_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "📅 *EVENTS & ACTIVITIES*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Plan and manage upcoming church programs.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def church_library_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📖 Open Unified Digital Library", callback_data='church_library')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("➡️ Proceed", callback_data='church_projects_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "📚 *DIGITAL LIBRARY ACCESS*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Enter the multi-language media hub to access sermons, Bible study materials, and church publications.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def church_projects_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🏗️ Building Fund", callback_data='cb_building')],
        [InlineKeyboardButton("🌍 Outreach Programs", callback_data='cb_outreach')],
        [InlineKeyboardButton("🚀 Mission Updates", callback_data='cb_missions')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_church'), InlineKeyboardButton("➡️ Proceed", callback_data='menu_service')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🏗️ *CHURCH PROJECTS*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Tracking progress for ongoing mission projects.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def giving_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Main menu for Tithes, Offerings, and Donations."""
    user = update.effective_user
    portal_url = f"{config.PUBLIC_URL}/giving/{user.id}"
    
    keyboard = [
        [InlineKeyboardButton("💰 Tithes", callback_data='give_tithe'), InlineKeyboardButton("🤲 Offerings", callback_data='give_offering')],
        [InlineKeyboardButton("🌱 Seeds", callback_data='give_seed'), InlineKeyboardButton("🎁 NGO Donations", callback_data='give_donation')],
    ]
    
    if "localhost" in config.PUBLIC_URL or "127.0.0.1" in config.PUBLIC_URL:
        # Hide the broken button and show instruction
        keyboard.append([InlineKeyboardButton("ℹ️ Setup Portal Link", callback_data='setup_portal_link')])
    else:
        keyboard.append([InlineKeyboardButton("🚀 ALEM Giving Portal", url=portal_url)])
        
    keyboard.append([InlineKeyboardButton("↩️ Back", callback_data='main_menu')])
    
    text = (
        "🙏 *HONOUR THE LORD WITH YOUR SUBSTANCE*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Your giving empowers the ministry and extends hope to the forgotten.\n\n"
        "📍 *Bank Details:*\n"
        "🏦 *Bank:* ALEM Ministry Bank\n"
        "🔢 *Account:* 1234567890\n"
        "✨ *Ref:* [Your Name/Phone]\n\n"
        "_Select a category to notify the treasury or use the portal link for instant payment._"
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
