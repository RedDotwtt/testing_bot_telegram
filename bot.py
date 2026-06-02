import asyncio
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import init_db, add_user, save_result
from models import ItemCollection, Engine, Statistics

BOT_TOKEN = "8536884459:AAHVyDgopj0nBX1g_rEN4pFr7teOXnoQtM4"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Стан для відстеження проходження тесту
class TestProcess(StatesGroup):
    answering = State()

# Словник для зберігання активних сесій (Engine) у багатопотоковому режимі
active_sessions = {}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    init_db()
    add_user(str(message.from_user.id), message.from_user.username)
    await message.answer("Привіт! Я бот для тестування. Натисни /choose_test, щоб вибрати тест.")

@dp.message(Command("choose_test"))
async def choose_test(message: types.Message):
    # Зчитуємо доступні тести з папки
    kb = []
    for file in os.listdir("tests_data"):
        if file.endswith(".yaml"):
            collection = ItemCollection(f"tests_data/{file}")
            btn = InlineKeyboardButton(text=collection.test_name, callback_data=f"start_test:{file}")
            kb.append([btn])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=kb)
    await message.answer("Оберіть тест:", reply_markup=keyboard)

@dp.callback_query(F.data.startswith("start_test:"))
async def start_test(callback: types.CallbackQuery, state: FSMContext):
    filename = callback.data.split(":")[1]
    collection = ItemCollection(f"tests_data/{filename}")
    collection.shuffle() # Перемішуємо питання [cite: 52]
    
    engine = Engine(collection)
    user_id = callback.from_user.id
    active_sessions[user_id] = engine
    
    await state.set_state(TestProcess.answering)
    await callback.message.answer(f"Починаємо тест: {collection.test_name}")
    await send_next_question(callback.message, user_id, state)
    await callback.answer()

async def send_next_question(message, user_id, state: FSMContext):
    engine = active_sessions.get(user_id)
    question = engine.get_next_question()
    
    if question:
        kb = []
        for idx, option in enumerate(question.options):
            btn = InlineKeyboardButton(text=option, callback_data=f"ans:{question.id}:{idx}")
            kb.append([btn])
        keyboard = InlineKeyboardMarkup(inline_keyboard=kb)
        
        await message.answer(question.question, reply_markup=keyboard)
    else:
        # Тест завершено
        score = Statistics.calculate_score(engine)
        db_user_id = add_user(str(user_id), "User") # Отримуємо внутрішній ID з БД
        save_result(db_user_id, 1, score) # В ідеалі test_id теж динамічний
        
        await message.answer(f"Тест завершено! Твій результат: {score:.2f}%")
        await state.clear()
        del active_sessions[user_id]

@dp.callback_query(TestProcess.answering, F.data.startswith("ans:"))
async def process_answer(callback: types.CallbackQuery, state: FSMContext):
    data = callback.data.split(":")
    item_id = int(data[1])
    answer_idx = int(data[2])
    
    user_id = callback.from_user.id
    engine = active_sessions.get(user_id)
    engine.record_answer(item_id, answer_idx)
    
    # Видаляємо кнопки з попереднього повідомлення для чистоти інтерфейсу
    await callback.message.edit_reply_markup(reply_markup=None)
    await send_next_question(callback.message, user_id, state)
    await callback.answer()

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())