import os
import logging
import requests
from io import BytesIO
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Updater,
    CommandHandler,
    CallbackQueryHandler,
    CallbackContext,
)

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")
SUPABASE_BASE_URL = "https://YOUR_SUPABASE_URL.supabase.co/storage/v1/object/public/lectures"

# Subject configuration
SUBJECTS = {
    "Internet Technologies": {
        "code": "internet-tech",
        "lectures": 12
    },
    "Computer Networks and Communication": {
        "code": "networks",
        "lectures": 12
    },
    "Research Methods": {
        "code": "research-methods",
        "lectures": 11
    },
    "Object-Oriented Software Engineering": {
        "code": "oop",
        "lectures": 12
    },
    "Web Application Design": {
        "code": "web-app-design",
        "lectures": 13
    }
}

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Handle /start command
def start(update: Update, context: CallbackContext) -> None:
    keyboard = [
        [InlineKeyboardButton(subject, callback_data=f"subject:{subject}")]
        for subject in SUBJECTS
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    update.message.reply_text("Please select a subject:", reply_markup=reply_markup)

# Handle subject selection
def select_subject(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    
    subject_name = query.data.split(":")[1]
    subject = SUBJECTS[subject_name]
    
    keyboard = [
        [InlineKeyboardButton(str(i), callback_data=f"lecture:{subject['code']}:{i}")]
        for i in range(1, subject["lectures"] + 1)
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    query.edit_message_text(f"Selected: {subject_name}\nChoose lecture number:", reply_markup=reply_markup)

# Handle lecture selection
def select_lecture(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    
    _, subject_code, lecture_number = query.data.split(":")
    subject_name = next(name for name, data in SUBJECTS.items() if data["code"] == subject_code)
    
    keyboard = [
        [
            InlineKeyboardButton("PDF", callback_data=f"file:{subject_code}:{lecture_number}:pdf"),
            InlineKeyboardButton("Video", callback_data=f"file:{subject_code}:{lecture_number}:video"),
            InlineKeyboardButton("Lab", callback_data=f"file:{subject_code}:{lecture_number}:lab"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    query.edit_message_text(f"Selected: {subject_name} Lecture {lecture_number}\nChoose file type:", reply_markup=reply_markup)

# Handle file request and send file
def send_file(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    
    _, subject_code, lecture_number, file_type = query.data.split(":")
    
    # Map file types to URL patterns
    file_types = {
        "pdf": "pdf.pdf",
        "video": "video.mp4",
        "lab": "lab.pdf"
    }
    
    file_url = f"{SUPABASE_BASE_URL}/{subject_code}/lecture{lecture_number}/{file_types[file_type]}"
    
    try:
        response = requests.get(file_url)
        response.raise_for_status()
        
        file_bytes = BytesIO(response.content)
        file_bytes.seek(0)
        
        if file_type in ["pdf", "lab"]:
            context.bot.send_document(
                chat_id=query.message.chat_id,
                document=file_bytes,
                filename=f"Lecture{lecture_number}_{file_type}.pdf"
            )
        elif file_type == "video":
            context.bot.send_video(
                chat_id=query.message.chat_id,
                video=file_bytes
            )
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching file: {e}")
        query.edit_message_text("⚠️ File not found. Please try another lecture or file type.")

# Main function
def main() -> None:
    updater = Updater(BOT_TOKEN)
    dispatcher = updater.dispatcher

    # Register handlers
    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CallbackQueryHandler(select_subject, pattern=r"^subject:"))
    dispatcher.add_handler(CallbackQueryHandler(select_lecture, pattern=r"^lecture:"))
    dispatcher.add_handler(CallbackQueryHandler(send_file, pattern=r"^file:"))

    # Start the Bot
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()

