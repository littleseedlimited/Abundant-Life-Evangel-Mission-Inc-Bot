from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import config

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays help information about the bot."""
    help_text = (
        "📖 *SUPER BOT HELP CENTER*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Here are the available commands and features:\n\n"
        "🚀 *General Commands*\n"
        "/start - Launch the main dashboard\n"
        "/register - Join the mission and NGO\n"
        "/help - Show this guide\n"
        "/about - Learn about our mission and founder\n\n"
        "⛪ *Church Features*\n"
        "• Access sermons in the Digital Library\n"
        "• Track your tithes and offerings\n"
        "• Request spiritual or family support\n\n"
        "🤲 *NGO Features*\n"
        "• Register as a beneficiary\n"
        "• Track community project progress\n"
        "• Join our partnership portal\n\n"
        "💡 *Tip:* Use the buttons in the main menu for the best experience."
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays information about the mission and founder."""
    keyboard = [
        [InlineKeyboardButton("🌐 Visit Website", url=config.WEBSITE_URL)],
        [InlineKeyboardButton("📺 Watch Live Services", url="https://youtube.com/@AbundantLifeMission")] # Placeholder
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    about_text = (
        "🌟 *ABOUT ABUNDANT LIFE*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"*{config.CHURCH_NAME}*\n"
        "A ministry dedicated to spiritual abundance and community impact.\n\n"
        f"👤 *Founder:* {config.FOUNDER}\n"
        "Apostle Eugene Ogu is a visionary leader devoted to the empowerment of the less privileged and the spread of the Gospel.\n\n"
        "🤲 *Arm of Hope Foundation*\n"
        "Our NGO arm focuses on community outreach, skill acquisition, and humanitarian aid.\n\n"
        "🙏 *Our Vision*\n"
        "To reach the unreached and empower the underserved through the love of Christ."
    )
    await update.message.reply_text(about_text, reply_markup=reply_markup, parse_mode='Markdown')
