import logging
import datetime
from telegram.ext import Application
import database

async def send_scheduled_message(application: Application, job_type: str, content: str, is_reminder: bool = False):
    """Sends a scheduled message to all members who have engagements enabled."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT telegram_id FROM members WHERE engagement_enabled = 1")
    members = cursor.fetchall()
    conn.close()
    
    prefix = "🔔 *EARLY REMINDER (10 mins to go)*\n" if is_reminder else "✨ *SPIRITUAL ENGAGEMENT*\n"
    message_text = f"{prefix}━━━━━━━━━━━━━━━━━━━━\n*{job_type}*\n\n{content}\n\n_Reflecting Apostle Eugene Ogu's Vision_"

    for member in members:
        try:
            await application.bot.send_message(chat_id=member[0], text=message_text, parse_mode='Markdown')
        except Exception as e:
            logging.error(f"Failed to send scheduled message to {member[0]}: {e}")

def setup_scheduler(application: Application):
    job_queue = application.job_queue
    
    schedule = [
        (datetime.time(hour=6), "Daily Devotional", "🌅 Start your day with divine guidance and scripture."),
        (datetime.time(hour=9), "Church Activity Reminder", "📅 Stay informed about our upcoming ALEM events."),
        (datetime.time(hour=12), "Inspirational Insight", "📖 A byte of wisdom to nourish your soul today."),
        (datetime.time(hour=15), "Prayer Prompt", "🙏 Let us join our hearts in prayer for the NGO and the world."),
        (datetime.time(hour=18), "Evening Reflection", "🌙 Meditate on the goodness of God as the day closes."),
        (datetime.time(hour=20), "Program Preview", "🔜 Prepare for tomorrow's spiritual journey with us.")
    ]

    for time, job_type, content in schedule:
        # Main Job
        job_queue.run_daily(lambda c, jt=job_type, ct=content: send_scheduled_message(application, jt, ct), time=time)
        
        # 10-minute Reminder Job
        reminder_time = (datetime.datetime.combine(datetime.date.today(), time) - datetime.timedelta(minutes=10)).time()
        job_queue.run_daily(lambda c, jt=job_type, ct=content: send_scheduled_message(application, jt, ct, is_reminder=True), time=reminder_time)

    logging.info("Super Bot Scheduler: 6 daily cycles + 10-min reminders active.")
