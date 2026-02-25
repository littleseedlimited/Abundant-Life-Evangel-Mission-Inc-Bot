import sqlite3
import config

def get_connection():
    return sqlite3.connect(config.DATABASE_PATH, timeout=20)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 🚀 Enable WAL Mode for better concurrency (Multiple readers, one writer)
    cursor.execute('PRAGMA journal_mode=WAL;')

    # Enhanced Members Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id BIGINT UNIQUE,
            full_name TEXT,
            phone TEXT,
            email TEXT,
            gender TEXT,
            address TEXT,
            location TEXT, -- Map Pin Lat/Long
            member_type TEXT, -- New Believer, etc.
            interests TEXT, -- Dept interests
            skills TEXT,
            is_verified BOOLEAN DEFAULT FALSE, -- OTP verified
            role TEXT DEFAULT 'Member', -- SuperAdmin, Admin, Member, Premium
            is_banned BOOLEAN DEFAULT 0,
            engagement_enabled BOOLEAN DEFAULT 1,
            preferred_language TEXT DEFAULT 'English',
            reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Apostolic Shift Table (Rebranded from Mindset)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apostolic_shift (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quote TEXT,
            source TEXT, -- sermon, book, article
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Chat History (For AI Companion Memory)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id BIGINT,
            role TEXT, -- user, assistant
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Migrations for existing tables
    try:
        cursor.execute('ALTER TABLE apostolic_mindset RENAME TO apostolic_shift')
    except sqlite3.OperationalError:
        pass
    
    try:
        cursor.execute('ALTER TABLE members ADD COLUMN engagement_enabled INTEGER DEFAULT 1')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE members ADD COLUMN preferred_language TEXT DEFAULT "English"')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE members ADD COLUMN is_banned INTEGER DEFAULT 0')
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute('ALTER TABLE members ADD COLUMN role TEXT DEFAULT "Member"')
    except sqlite3.OperationalError:
        pass
    conn.commit()
    # Financial Systems (TimescaleDB style structure)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS finances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER,
            amount DECIMAL(18, 2),
            category TEXT, -- Tithe, Offering, Project, Building Fund
            description TEXT,
            transaction_type TEXT, -- Income, Expense
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Digital Library
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS library (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            content_type TEXT, -- Sermon, Article, Bible Study, Magazine
            media_url TEXT, -- Cloudinary/S3 link
            transcript TEXT,
            summary TEXT, -- AI Generated
            local_translations TEXT, -- Store as JSON string in SQLite
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Three-Tier Support System
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS support_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER,
            category TEXT, -- Spiritual, Financial, Health, Family, General
            challenge_description TEXT,
            urgency_level INTEGER, -- Tier 1, 2, 3
            status TEXT DEFAULT 'Open',
            pastor_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Engagement Jobs Tracking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS engagement_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER,
            job_type TEXT, -- Devotional, Reminder, Prayer Prompt, etc.
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    # Quiz Leaderboard
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quiz_leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id BIGINT,
            user_name TEXT,
            score INTEGER,
            category TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # User Playlists
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_playlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id BIGINT,
            sermon_id INTEGER,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, sermon_id)
        )
    ''')
    conn.commit()
    # Remove early conn.close() to avoid error in the rest of the function

    # Activities/Events Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            description TEXT,
            date TIMESTAMP,
            is_recurring BOOLEAN DEFAULT 0
        )
    ''')

    # Daily Devotionals Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devotionals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            content TEXT,
            date DATE UNIQUE
        )
    ''')

    # Distress Calls Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS distress_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER,
            message TEXT,
            status TEXT DEFAULT 'Pending',
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (member_id) REFERENCES members (id)
        )
    ''')

    # Youth Events Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS youth_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            event_date TEXT,
            event_time TEXT,
            location TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

def add_library_entry(title, content_type, media_url, summary=None, transcript=None, local_translations=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO library (title, content_type, media_url, summary, transcript, local_translations)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (title, content_type, media_url, summary, transcript, local_translations))
    conn.commit()
    conn.close()

def save_member(user_data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO members (telegram_id, full_name, phone, email, gender, address, location, member_type, interests, skills)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_data.get('telegram_id'),
        user_data.get('full_name'),
        user_data.get('phone'),
        user_data.get('email'),
        user_data.get('gender'),
        user_data.get('address'),
        user_data.get('location'),
        user_data.get('member_type'),
        user_data.get('interests'),
        user_data.get('skills')
    ))
    conn.commit()
    conn.close()

def get_all_library_items():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, content_type FROM library ORDER BY created_at DESC')
    items = cursor.fetchall()
    conn.close()
    return items

def save_chat_message(telegram_id, role, content):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO chat_history (telegram_id, role, content)
        VALUES (?, ?, ?)
    ''', (telegram_id, role, content))
    conn.commit()
    conn.close()

def get_chat_context(telegram_id, limit=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT role, content FROM chat_history 
        WHERE telegram_id = ? 
        ORDER BY created_at DESC LIMIT ?
    ''', (telegram_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows[::-1] # Return in chronological order

def is_user_banned(telegram_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT is_banned FROM members WHERE telegram_id = ?', (telegram_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else False

def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, telegram_id, full_name, role, is_banned FROM members')
    users = cursor.fetchall()
    conn.close()
    return users

def update_user_status(telegram_id, status_type, value):
    conn = get_connection()
    cursor = conn.cursor()
    if status_type == 'ban':
        cursor.execute('UPDATE members SET is_banned = ? WHERE telegram_id = ?', (value, telegram_id))
    elif status_type == 'role':
        cursor.execute('UPDATE members SET role = ? WHERE telegram_id = ?', (value, telegram_id))
    elif status_type == 'delete':
        cursor.execute('DELETE FROM members WHERE telegram_id = ?', (telegram_id,))
    conn.commit()
    conn.close()

def delete_library_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM library WHERE id = ?', (item_id,))
    conn.commit()
    conn.close()

def get_random_shift_quote():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT quote, source FROM apostolic_shift ORDER BY RANDOM() LIMIT 1')
    result = cursor.fetchone()
    conn.close()
    if result:
        return {"quote": result[0], "source": result[1]}
    return {"quote": "Except We Care, the People Perish.", "source": "Apostle Eugene Ogu"}

def save_quiz_score(user_id, user_name, score, category):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO quiz_leaderboard (user_id, user_name, score, category)
        VALUES (?, ?, ?, ?)
    ''', (user_id, user_name, score, category))
    conn.commit()
    conn.close()

def get_quiz_leaderboard(limit=10):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT user_name, SUM(score) as total_score 
        FROM quiz_leaderboard 
        GROUP BY user_id 
        ORDER BY total_score DESC LIMIT ?
    ''', (limit,))
    results = cursor.fetchall()
    conn.close()
    return results

def add_to_playlist(user_id, sermon_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO user_playlists (user_id, sermon_id) VALUES (?, ?)', (user_id, sermon_id))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success

def get_user_playlist(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT s.id, s.title, s.preacher 
        FROM user_playlists p
        JOIN sermons s ON p.sermon_id = s.id
        WHERE p.user_id = ?
    ''', (user_id,))
    playlist = cursor.fetchall()
    conn.close()
    return playlist

def add_youth_event(title, description, event_date, event_time, location):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO youth_events (title, description, event_date, event_time, location)
        VALUES (?, ?, ?, ?, ?)
    ''', (title, description, event_date, event_time, location))
    conn.commit()
    conn.close()

def get_all_youth_events():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, description, event_date, event_time, location FROM youth_events ORDER BY event_date ASC')
    events = cursor.fetchall()
    conn.close()
    return events

def update_youth_event(event_id, title, description, event_date, event_time, location):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE youth_events 
        SET title = ?, description = ?, event_date = ?, event_time = ?, location = ?
        WHERE id = ?
    ''', (title, description, event_date, event_time, location, event_id))
    conn.commit()
    conn.close()

def delete_youth_event(event_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM youth_events WHERE id = ?', (event_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
