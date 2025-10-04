import logging, random, os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler, filters
)

# ===== LOGGING SETUP =====
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ===== BOT TOKEN =====
BOT_TOKEN = os.environ.get("8492919262:AAFBxYGGugs4ekIbgXhRqTdwinw6sFSF7xw")
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN environment variable not set!")

print("✅ BOT_TOKEN loaded successfully (first 10 chars):", BOT_TOKEN[:10], "...")

# ===== ADMIN ID =====
ADMIN_ID = "1670975633"   # keep as string for consistency

# ===== QUESTION BANK =====
QUESTIONS = [
    {"id": "q1", "text": "Photosynthesis ka light reaction kaha hota hai?",
     "options": ["Stroma", "Thylakoid membrane", "Cytoplasm", "Outer membrane"], "correct_index": 1},
    {"id": "q2", "text": "Plant me xylem ka kaam kya hai?",
     "options": ["Water transport", "Food transport", "Gas exchange", "Support only"], "correct_index": 0},
    {"id": "q3", "text": "Mitochondria ko cell ka powerhouse kyu kehte hai?",
     "options": ["ATP banata hai", "DNA store karta hai", "Protein banata hai", "Chlorophyll hota hai"], "correct_index": 0},
]

# user_data: {user_id: {"remaining": [...], "attempts": {qid: idx}, "skipped": [], "name": ""}}
user_data = {}

# ===== HELPERS =====
def build_keyboard(question):
    buttons = [[InlineKeyboardButton(text=f"{i+1}. {opt}", callback_data=f"{question['id']}|{i}")] for i, opt in enumerate(question["options"])]
    buttons.append([InlineKeyboardButton(text="⏭ Skip", callback_data=f"{question['id']}|skip")])
    buttons.append([InlineKeyboardButton(text="❌ Not Attempt", callback_data=f"{question['id']}|not_attempt")])
    return InlineKeyboardMarkup(buttons)

# (baaki tumhara code same hi rahega...)

# ===== APPLICATION SETUP =====
def main():
    logger.info("🚀 Starting bot initialization...")

    try:
        app = ApplicationBuilder().token(BOT_TOKEN).build()
    except Exception as e:
        logger.error(f"❌ Error initializing Application: {e}")
        raise

    # Handlers setup (same as tumhara code)
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start_quiz)],
        states={
            "NAME_INPUT": [MessageHandler(filters.TEXT & ~filters.COMMAND, name_input)]
        },
        fallbacks=[CommandHandler("restart", restart)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(CommandHandler("add_question", add_question))
    app.add_handler(CommandHandler("delete_question", delete_question))
    app.add_handler(CommandHandler("details", details))
    app.add_handler(CommandHandler("restart", restart))

    logger.info("✅ Handlers added successfully.")
    print("Bot started...")

    try:
        app.run_polling()
    except Exception as e:
        logger.error(f"❌ Error while running polling: {e}")
        raise

if __name__ == "__main__":
    main()
