import asyncio
import os
import json

from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, \
    InlineKeyboardButton, CallbackQuery
from aiogram.fsm.state import State,StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv
from datetime import date, timedelta

load_dotenv()
TOKEN = os.getenv('BOT_TOKEN')

bot = Bot(token=TOKEN)
ADMIN_ID = int(os.getenv('ADMIN_ID'))
dp = Dispatcher()

main_keyboard=ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Записатися'), KeyboardButton(text='Послуги')],
        [KeyboardButton(text='Мій запис'), KeyboardButton(text='Контакти')],
        [KeyboardButton(text="Зв'язатися з майстром")]
],
    resize_keyboard=True
)

registration_keyboard =ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Чоловіча стрижка'), KeyboardButton(text='Стрижка + борода')],
        [KeyboardButton(text='Оформлення бороди'),KeyboardButton(text='Гоління')],
        [KeyboardButton(text='Скасувати')]

    ],resize_keyboard=True
)
cancel_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text='Скасувати')]], resize_keyboard=True)


def save_booking(booking):
    with open('data.json', 'w', encoding='utf-8') as f:
        json.dump(booking, f, ensure_ascii=False)

def load_booking():
    try:
        with open('data.json', 'r', encoding='utf-8') as f:
            loaded = json.load(f)
    except FileNotFoundError:
        loaded = []
    return loaded

class Booking(StatesGroup):
    service = State()
    date = State()
    time = State()
    name = State()
    phone = State()
    comment = State()
times = ['10:00', '11:00', '12:00', '13:00','14:00','15:00','16:00','17:00']
services = ['Чоловіча стрижка', 'Стрижка + борода', 'Оформлення бороди', 'Гоління']
@dp.message(CommandStart())
async def start_command(message:Message):
    await message.answer(f'Привіт {message.from_user.first_name}',reply_markup=main_keyboard)

@dp.message(F.text=='Скасувати')
async def cancel_handler(message:Message,state:FSMContext):
    await state.clear()
    await message.answer('Скасовано',reply_markup=main_keyboard)
@dp.message(F.text=='Записатися')
async def registration_handler(message:Message,state: FSMContext):
    await message.answer('✂️ Наші послуги:\n- Чоловіча стрижка — 400 грн\n- Стрижка + борода — 600 грн\n- Оформлення бороди — 250 грн\n- Гоління — 300 грн\nОбирайте послугу яка вас цікавить',reply_markup=registration_keyboard)
    await state.set_state(Booking.service)


def get_dates():
    result = []
    for i in range(1, 8):
        day = date.today() + timedelta(days=i)
        result.append(day.strftime('%d.%m'))
    return result


@dp.message(Booking.service)
async def choose_service (message:Message, state:FSMContext):
    if message.text in services:
        await state.update_data(service=message.text)
        await message.answer(f'Ви обрали: {message.text}')
        rows=[]
        for d in get_dates():
            rows.append([KeyboardButton(text=d)])
        rows.append([KeyboardButton(text='Скасувати')])
        kb = ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
        await message.answer('Оберіть дату',reply_markup=kb)
        await state.set_state(Booking.date)
    else:
        await message.answer('Будь ласка, оберіть послугу кнопкою')

@dp.message(Booking.date)
async def choose_date(message:Message,state:FSMContext):
    if message.text in get_dates():
        await state.update_data(date=message.text)
        rows = []
        for t in times:
            rows.append([KeyboardButton(text=t)])
        rows.append([KeyboardButton(text='Скасувати')])
        kb = ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
        await message.answer('Оберіть час', reply_markup=kb)
        await state.set_state(Booking.time)
    else:
        await message.answer('Оберіть дату кнопкою')

@dp.message(Booking.time)
async def choose_time(message:Message,state:FSMContext):
    if message.text in times:
        await state.update_data(time=message.text)
        await message.answer("Введіть ваше ім'я",reply_markup=cancel_keyboard)
        await state.set_state(Booking.name)
    else:
        await message.answer('Оберіть час кнопкою')

@dp.message(Booking.name)
async def get_name(message:Message, state:FSMContext):
    if message.text is None:
        await message.answer("Це не зовсім ім'я. \nНапишіть ще раз текстом")
        return
    await state.update_data(name=message.text)
    await message.answer('Введіть номер вашого телефону: ')
    await state.set_state(Booking.phone)

@dp.message(Booking.phone)
async def get_phone(message:Message,state:FSMContext):
    if message.text is None:
        await message.answer("Це не зовсім номер телефону. \nНапишіть номер текстом")
        return
    phone = message.text.strip()
    digits = phone.replace('+', '')
    if digits.isdigit() and 10 <= len(digits) <= 13:
        await state.update_data(phone=phone)
        await message.answer('Напишіть коментар до вашої заявки: ')
        await state.set_state(Booking.comment)
    else:
        await message.answer('Це не схоже на номер.\nСпробуйте ще раз')

@dp.message(Booking.comment)
async def get_comment(message:Message, state:FSMContext):
    if message.text is None:
        await message.answer("Це не зовсім коментар. \nНапишіть ще раз текстом")
        return
    await state.update_data(comment=message.text)
    await state.update_data(user_id=message.from_user.id)
    data = await state.get_data()
    applications = load_booking()
    applications.append(data)
    save_booking(applications)
    user_request = f"Дякую!\nВаша заявка:\nпослуга: {data['service']}\nдата: {data['date']}\nчас: {data['time']}\nім'я: {data['name']}\nтелефон: {data['phone']}\nкоментар: {data['comment']}\n"
    user_request_new = f"Нова заявка:\nпослуга: {data['service']}\nдата: {data['date']}\nчас: {data['time']}\nім'я: {data['name']}\nтелефон: {data['phone']}\nкоментар: {data['comment']}\n"
    await  message.answer(user_request, reply_markup=main_keyboard)
    await bot.send_message(ADMIN_ID,f'{user_request_new}')

    await state.clear()


async def main():
    await dp.start_polling(bot)

asyncio.run(main())