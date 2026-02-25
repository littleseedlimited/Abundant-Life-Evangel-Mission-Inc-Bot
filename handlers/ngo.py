from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

async def ngo_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🎨 Media Galleria", callback_data='ngo_galleria')],
        [InlineKeyboardButton("🏗️ Major Works & Projects", callback_data='ngo_major_works')],
        [InlineKeyboardButton("👥 Beneficiary Hub", callback_data='ngo_beneficiary_dept')],
        [InlineKeyboardButton("🗓️ Program Management", callback_data='ngo_program_dept')],
        [InlineKeyboardButton("📈 Analytics & Reporting", callback_data='ngo_reporting_dept')],
        [InlineKeyboardButton("🤝 Partnership Portal", callback_data='ngo_partnership_dept')],
        [InlineKeyboardButton("↩️ Back", callback_data='main_menu'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_galleria')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = (
        "🕊️ *ARM OF HOPE FOUNDATION (NGO)*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "*'Except We Care, the People Perish'*\n\n"
        "Welcome to the humanitarian arm of ALEM. Founded by Apostle Eugene Ogu, "
        "our NGO is dedicated to extending hope, providing relief, and empowering the forgotten. "
        "Through our various pillars, we provide portable water, quality education, and healthcare to underserved communities.\n\n"
        "Explore our impact and join us in making the world a better place."
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    else:
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

async def ngo_major_works(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🏗️ *OUR MAJOR WORKS & IMPACT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "• *Portable Water*: Over 19 borehole projects completed across various communities.\n"
        "• *Education*: Built a primary school in Dogo Nahawa, Jos, for children impacted by crisis; awarded scholarships to 1,500+ orphans.\n"
        "• *Healthcare*: Ongoing medical outreach and support for indigent patients.\n"
        "• *Empowerment*: Skill acquisition and business support for vulnerable individuals.\n\n"
        "Every project is a step towards a brighter future."
    )
    keyboard = [
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_beneficiary_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def ngo_galleria(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎨 *MEDIA GALLERIA*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Witness the transformation and the smiles of hope.\n\n"
        "📺 *Videos*: [Watch our impact](https://youtube.com/@AbundantLifeMission)\n"
        "📸 *Photos*: [View our outreach](https://armofhope.org.ng)\n\n"
        "_Updating with real-time media feeds..._"
    )
    keyboard = [
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_major_works')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def ngo_beneficiary_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📝 Registration", callback_data='ngo_cb_reg')],
        [InlineKeyboardButton("📋 Needs Assessment", callback_data='ngo_cb_needs')],
        [InlineKeyboardButton("📁 Case Files", callback_data='ngo_cb_cases')],
        [InlineKeyboardButton("📈 Progress Tracking", callback_data='ngo_cb_progress')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_program_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "👥 *BENEFICIARY HUB*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Managing beneficiary registration and progress.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def ngo_program_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🏠 Community", callback_data='ngo_cb_comm')],
        [InlineKeyboardButton("🎓 Education", callback_data='ngo_cb_edu')],
        [InlineKeyboardButton("🏥 Medical", callback_data='ngo_cb_med')],
        [InlineKeyboardButton("⚒️ Skills", callback_data='ngo_cb_skills')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_reporting_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🗓️ *PROGRAM MANAGEMENT*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Overseeing focal NGO programs and outreach.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def ngo_reporting_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📈 Impact Metrics", callback_data='ngo_cb_impact')],
        [InlineKeyboardButton("📄 Donor Reports", callback_data='ngo_cb_don_reports')],
        [InlineKeyboardButton("⚖️ Compliance", callback_data='ngo_cb_grant')],
        [InlineKeyboardButton("⭐ Success Stories", callback_data='ngo_cb_success')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_partnership_dept')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "📊 *ANALYTICS & REPORTING*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        " NGO impact tracking and transparency reports.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def ngo_partnership_dept(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🙋 Volunteers", callback_data='ngo_cb_vols')],
        [InlineKeyboardButton("🤝 Donors", callback_data='ngo_cb_donors')],
        [InlineKeyboardButton("🏢 Partners", callback_data='ngo_cb_orgs')],
        [InlineKeyboardButton("↩️ Back", callback_data='menu_ngo'), InlineKeyboardButton("➡️ Proceed", callback_data='ngo_galleria')],
        [InlineKeyboardButton("🏠 Main Menu", callback_data='main_menu')]
    ]
    await update.callback_query.message.edit_text(
        "🤝 *PARTNERSHIP PORTAL*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Managing external relations and support.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
