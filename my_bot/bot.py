import os
import logging
import requests
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv
import db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)

db.init_db()

user_quiz_state = {}

QUIZ_QUESTIONS = [
    {"q": "Скільки часу розкладається пластикова пляшка?", "a": ["До 50 років", "Близько 450 років", "Вона не розкладається"], "c": 1},
    {"q": "Який контейнер призначений для паперу?", "a": ["Синій", "Жовтий", "Зелений"], "c": 0},
    {"q": "Чи можна викидати енергозберігаючі лампи у звичайний смітник?", "a": ["Так", "Ні, вони містять ртуть", "Тільки розбиті"], "c": 1},
    {"q": "Що найбільше забруднює світовий океан?", "a": ["Пластик", "Папір", "Скло"], "c": 0},
    {"q": "Який найкращий спосіб зменшити кількість сміття?", "a": ["Спалювати його", "Багаторазове використання", "Закопувати"], "c": 1}
]

@bot.message_handler(commands=['start'])
def send_welcome(message):
    logger.info(f"Користувач {message.chat.username} запустив бота")
    bot.reply_to(message, "Привіт! Я EcoClassifier Бот. Скористайся /menu або дізнайся курс валют через /usd.")

@bot.message_handler(commands=['menu'])
def send_menu(message):
    bot.send_message(message.chat.id, "Доступні команди:\n/quiz — почати вікторину з екології\n/stats — переглянути рекорди\n/usd — актуальний курс валют")

@bot.message_handler(commands=['usd'])
def get_usd_course(message):
    logger.info(f"Користувач {message.chat.username} запросив курс USD")
    try:
        url = "https://privatbank.ua"
        response = requests.get(url).json()
        usd_data = next(item for item in response if item['ccy'] == 'USD')
        buy = round(float(usd_data['buy']), 2)
        sale = round(float(usd_data['sale']), 2)
        bot.send_message(message.chat.id, f"💵 Курс USD (ПриватБанк):\nКупівля: {buy} грн\nПродаж: {sale} грн")
    except Exception as e:
        logger.error(f"Помилка отримання API курсу: {e}")
        bot.send_message(message.chat.id, "Не вдалося отримати курс валют. Спробуйте пізніше.")

@bot.message_handler(commands=['quiz'])
def start_quiz(message):
    user_id = message.chat.id
    user_quiz_state[user_id] = {"current_q": 0, "score": 0}
    send_question(user_id)

def send_question(user_id):
    state = user_quiz_state[user_id]
    q_index = state["current_q"]
    
    if q_index < len(QUIZ_QUESTIONS):
        question_data = QUIZ_QUESTIONS[q_index]
        markup = InlineKeyboardMarkup()
        for idx, answer in enumerate(question_data["a"]):
            markup.add(InlineKeyboardButton(answer, callback_data=f"quiz_{idx}"))
        
        bot.send_message(user_id, f"Запитання {q_index + 1}/5: {question_data['q']}", reply_markup=markup)
    else:
        score = state["score"]
        total = len(QUIZ_QUESTIONS)
        username = bot.get_chat(user_id).username
        db.save_result(username, score, total)
        
        bot.send_message(user_id, f"🎉 Вікторину завершено! Ваш результат: {score}/{total}. Результат записано в базу даних SQLite.")
        del user_quiz_state[user_id]

@bot.callback_query_handler(func=lambda call: call.data.startswith('quiz_'))
def handle_quiz_answer(call):
    user_id = call.message.chat.id
    if user_id not in user_quiz_state:
        return
        
    selected_idx = int(call.data.split('_')[1])
    state = user_quiz_state[user_id]
    q_index = state["current_q"]
    
    if selected_idx == QUIZ_QUESTIONS[q_index]["c"]:
        state["score"] += 1
        bot.answer_callback_query(call.id, "Правильно! 🎉")
    else:
        bot.answer_callback_query(call.id, "Неправильно ❌")
        
    state["current_q"] += 1
    bot.delete_message(user_id, call.message.message_id)
    send_question(user_id)

@bot.message_handler(commands=['stats'])
def show_stats(message):
    top_list = db.get_top_results()
    if not top_list:
        bot.send_message(message.chat.id, "База даних порожня. Станьте першим, хто пройде вікторину!")
        return
        
    text = "🏆 **Таблиця рекордів вікторини:**\n\n"
    for idx, row in enumerate(top_list):
        text += f"{idx+1}. @{row[0]} — {row[1]}/{row[2]} (записано: {row[3][:10]})\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

if __name__ == '__main__':
    logger.info("Бот успішно запущений...")
    bot.infinity_polling()
