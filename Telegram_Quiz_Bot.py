# telegram_quiz_bot_final.py
import logging, random, os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler, filters
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===== BOT TOKEN =====
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN environment variable not set!")

# ===== ADMIN ID =====
ADMIN_ID = 1670975633  # Change if needed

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

async def send_next_question(update, context, user_id):
    data = user_data.get(user_id)
    if not data:
        return
    if data["remaining"]:
        qid = data["remaining"].pop(0)
        question = next(q for q in QUESTIONS if q["id"] == qid)
        await context.bot.send_message(
            chat_id=user_id,
            text=f"Question {len(data['attempts']) + 1}/{len(QUESTIONS)}:\n❓ {question['text']}",
            reply_markup=build_keyboard(question),
            protect_content=True
        )
    elif data["skipped"]:
        data["remaining"] = data["skipped"]
        data["skipped"] = []
        await context.bot.send_message(chat_id=user_id, text="🔄 Retrying skipped questions...")
        await send_next_question(update, context, user_id)
    else:
        await show_results(update, context, user_id)

async def show_results(update, context, user_id):
    data = user_data[user_id]
    attempts = data["attempts"]
    score = 0
    result_lines = []
    answer_key = []

    for q in QUESTIONS:
        qid = q["id"]
        correct = q["correct_index"]
        if qid in attempts:
            chosen = attempts[qid]
            if chosen == "not_attempt":
                result_lines.append(f"⚪ Q: {q['text']} — Not Attempted")
            elif chosen == correct:
                score += 4
                result_lines.append(f"✅ Q: {q['text']}")
            else:
                score -= 1
                result_lines.append(f"❌ Q: {q['text']}")
        else:
            result_lines.append(f"⏭ Q: {q['text']} (Skipped)")

        answer_key.append(f"Q: {q['text']}\nAns: {q['options'][correct]}")

    result_text = "\n".join(result_lines)
    ans_text = "\n\n".join(answer_key)

    await context.bot.send_message(chat_id=user_id,
                                   text=f"🏆 Quiz Completed!\n\nScore: {score}\n\nResults:\n{result_text}\n\n📖 Answer Key:\n{ans_text}")

    if str(user_id) != str(ADMIN_ID):
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"📢 User @{update.effective_user.username} (ID: {user_id}) ka result:\n\n{result_text}"
        )

# ===== QUIZ FLOW =====
async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📚 Enter your name to start the quiz:")
    return "NAME_INPUT"

async def name_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    user_name = update.message.text.strip()
    user_data[user_id] = {
        "remaining": [q["id"] for q in QUESTIONS],
        "attempts": {},
        "skipped": [],
        "name": user_name
    }
    random.shuffle(user_data[user_id]["remaining"])
    await update.message.reply_text(f"Hello {user_name}! Starting your quiz now...")
    await send_next_question(update, context, user_id)
    return ConversationHandler.END

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = str(query.from_user.id)
    await query.answer()
    data = user_data.get(user_id)
    if not data:
        await query.answer("Start quiz with /start", show_alert=True)
        return

    qid, choice = query.data.split("|")
    if qid in data["attempts"]:
        await query.answer("Locked — already attempted.", show_alert=True)
        return

    if choice == "skip":
        data["skipped"].append(qid)
        await query.edit_message_text("⏭ Skipped.")
    elif choice == "not_attempt":
        data["attempts"][qid] = "not_attempt"
        await query.edit_message_text("⚪ Marked as Not Attempted. 0 Marks.")
    else:
        data["attempts"][qid] = int(choice)
        await query.edit_message_text("🔒 Answer locked.")

    await send_next_question(update, context, user_id)

# ===== ADMIN COMMANDS =====
async def add_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Only admin can add questions.")
        return
    text = update.message.text.split(" ", 1)
    if len(text) < 2:
        await update.message.reply_text("Use: /add_question Question text | Option1 | Option2 | Option3 | Option4 | CorrectOptionNumber")
        return
    try:
        q_parts = [p.strip() for p in text[1].split("|")]
        q_text = q_parts[0]
        options = q_parts[1:5]
        correct_index = int(q_parts[5]) - 1
        qid = f"q{len(QUESTIONS)+1}"
        QUESTIONS.append({"id": qid, "text": q_text, "options": options, "correct_index": correct_index})
        await update.message.reply_text(f"✅ Question added. ID: {qid}")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def delete_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Only admin can delete questions.")
        return
    text = update.message.text.split(" ", 1)
    if len(text) < 2:
        await update.message.reply_text("Use: /delete_question QuestionID")
        return
    qid = text[1].strip()
    global QUESTIONS
    QUESTIONS = [q for q in QUESTIONS if q["id"] != qid]
    await update.message.reply_text(f"✅ Question {qid} deleted.")

async def details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📝 Quiz Pattern:\n"
        "• Each question has 4 options.\n"
        "• Correct: +4, Wrong: -1, Not Attempt: 0\n"
        "• You can Skip a question and retry later.\n"
        "• Forwarding messages is disabled.\n"
        "• Commands: /start, /restart, /details"
    )

async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    if user_id in user_data:
        user_data[user_id]["remaining"] = [q["id"] for q in QUESTIONS]
        user_data[user_id]["skipped"] = []
        user_data[user_id]["attempts"] = {}
        random.shuffle(user_data[user_id]["remaining"])
        await update.message.reply_text("🔄 Quiz restarted.")
        await send_next_question(update, context, user_id)
    else:
        await update.message.reply_text("❌ Start quiz first using /start")

# ===== APPLICATION SETUP =====
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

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

    print("Bot started...")
    app.run_polling()

if __name__ == "__main__":
    main()
