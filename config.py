import os

# Telegram Bot Token
BOT_TOKEN = "8488348219:AAF8gnbNoWYdnwmGK3RHOTLu9iQESr6Uxok"

# Database Configuration (PostgreSQL)
DATABASE_PATH = "church_bot.db" # SQLite Fallback
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "abundant_life_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_PORT = os.getenv("DB_PORT", "5432")

# Cache & Session Management (Redis)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Storage Services
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "") # For Media
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY", "")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_KEY", "")
AWS_S3_BUCKET = os.getenv("AWS_S3_BUCKET", "")

# AI API Keys & Models
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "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")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "sk_e50349d8f753b1a5ea8d9f9a6c1603b895bbcc3c03f31dc0")
WHISPER_MODEL = "whisper-1"
GPT_MODEL = "gpt-4"
NLLB_MODEL = "nllb-200-distilled-600M" # Placeholder for local lang translation

# Admin IDs
SUPER_ADMIN_IDS = [5116548231] # Placeholder for the user's actual ID if the username fails
SUPER_ADMIN_USERNAMES = ["origichidiah"]

# Hugging Face (NLLB-200)
HF_API_KEY = os.getenv("HF_API_KEY", "")
HF_NLLB_URL = "https://api-inference.huggingface.co/models/facebook/nllb-200-distilled-600M"

# Church Details
CHURCH_NAME = "Abundant Life Evangel Mission Inc"
CHURCH_LOCATION = "Port Harcourt, Rivers State, Nigeria"
NGO_NAME = "Arm of Hope Foundation"
FOUNDER = "Apostle Eugene Ogu"
WEBSITE_URL = "https://www.google.com"  # Replace with actual website
# Web Server Configuration (For Large Uploads)
WEB_SERVER_PORT = int(os.getenv("PORT", 8080))
PUBLIC_URL = os.getenv("PUBLIC_URL", "http://localhost:8080")
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)
