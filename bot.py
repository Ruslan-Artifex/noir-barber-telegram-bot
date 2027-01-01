import asyncio
import os
import json
import html

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, \
    InlineKeyboardButton, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv
from datetime import date, timedelta, datetime

load_dotenv()
TOKEN = os.getenv('BOT_TOKEN')

bot = Bot(token=TOKEN)
ADMIN_ID = int(os.getenv('ADMIN_ID'))
dp = Dispatcher()

main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Записатися'), KeyboardButton(text='Мої записи')],
        [KeyboardButton(text='Контакти'), KeyboardButton(text='Про нас')],
        [KeyboardButton(text="Зв'язатися з майстром")]
    ],
    resize_keyboard=True
)

registration_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Чоловіча стрижка'), KeyboardButton(text='Стрижка + борода')],
        [KeyboardButton(text='Оформлення бороди'), KeyboardButton(text='Гоління')],
        [KeyboardButton(text='Скасувати')]
    ], resize_keyboard=True
)

cancel_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text='Скасувати')]],
    resize_keyboard=True
)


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


times = ['10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00']
services = ['Чоловіча стрижка', 'Стрижка + борода', 'Оформлення бороди', 'Гоління']
REMINDER_MINUTES = 60  # за скільки хвилин до візиту нагадувати клієнту


@dp.message(CommandStart())
async def start_command(message: Message):
    await message.answer(
        f"🖤 Вітаємо, {html.escape(message.from_user.first_name or '')}!\n\n"
        "<b>NOIR BARBER</b> — простір чоловічого стилю.\n\n"
        "Тут ти можеш обрати послугу, зручний час "
        "та записатися до майстра всього за декілька хвилин.\n\n"
        "✂️ Який образ створимо сьогодні?",
        reply_markup=main_keyboard,
        parse_mode="HTML"
    )


@dp.message(F.text == 'Скасувати')
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "❌ <b>ЗАПИС СКАСОВАНО</b>\n\n"
        "Не проблема! Якщо передумаєш — ми завжди чекатимемо на тебе.\n\n"
        "🖤 NOIR BARBER — твій стиль. Твої правила.",
        reply_markup=main_keyboard,
        parse_mode="HTML"
    )


@dp.message(F.text == 'Записатися')
async def registration_handler(message: Message, state: FSMContext):
    await message.answer(
        "✂️ <b>ОБЕРИ СВОЮ ПОСЛУГУ</b>\n\n"
        "🖤 <b>Чоловіча стрижка</b> — 400 грн\n"
        "💈 <b>Стрижка + борода</b> — 600 грн\n"
        "🪒 <b>Оформлення бороди</b> — 250 грн\n"
        "✨ <b>Гоління</b> — 300 грн\n\n"
        "Обери послугу, яка тебе цікавить.\n\n"
        "👇 Натискай на відповідну кнопку:",
        reply_markup=registration_keyboard,
        parse_mode="HTML"
    )
    await state.set_state(Booking.service)


def get_dates():
    result = []
    for i in range(1, 9):
        day = date.today() + timedelta(days=i)
        if day.weekday() == 6:
            continue
        result.append(day.strftime('%d.%m'))
    return result


@dp.message(Booking.service)
async def choose_service(message: Message, state: FSMContext):
    if message.text in services:
        await state.update_data(service=message.text)
        await message.answer(
            f"✅ Ти обрав: <b>{message.text}</b>\n\n"
            "Тепер обери зручну для себе дату.\n"
            "📅 Доступні дати наведені нижче:",
            parse_mode="HTML"
        )
        rows = []
        for d in get_dates():
            rows.append([KeyboardButton(text=d)])
        rows.append([KeyboardButton(text='Скасувати')])
        kb = ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
        await message.answer(
            "📅 <b>ОБЕРИ ДАТУ ВІЗИТУ</b>\n\n"
            "Вибери день, коли хочеш завітати до нас:",
            reply_markup=kb,
            parse_mode="HTML"
        )
        await state.set_state(Booking.date)
    else:
        await message.answer(
            "⚠️ Будь ласка, обери послугу за допомогою кнопок нижче."
        )


@dp.message(Booking.date)
async def choose_date(message: Message, state: FSMContext):
    if message.text in get_dates():
        await state.update_data(date=message.text)
        free = get_free_times(message.text)
        if not free:
            await message.answer(
                "😕 На жаль, на цю дату всі години вже зайняті.\n\n"
                "Будь ласка, обери іншу дату."
            )
            return
        rows = []
        for t in free:
            rows.append([KeyboardButton(text=t)])
        rows.append([KeyboardButton(text='Скасувати')])
        kb = ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
        await message.answer(
            f"📅 Дата візиту: <b>{message.text}</b>\n\n"
            "🕒 <b>ОБЕРИ ЗРУЧНИЙ ЧАС</b>\n\n"
            "Доступні години для запису:",
            reply_markup=kb,
            parse_mode="HTML"
        )
        await state.set_state(Booking.time)
    else:
        await message.answer(
            "⚠️ Обери дату за допомогою кнопок нижче."
        )


@dp.message(Booking.time)
async def choose_time(message: Message, state: FSMContext):
    data = await state.get_data()
    free = get_free_times(data['date'])
    if message.text in free:
        await state.update_data(time=message.text)
        await message.answer(
            f"✅ Час візиту: <b>{message.text}</b>\n\n"
            "👤 <b>ЯК ДО ТЕБЕ ЗВЕРТАТИСЯ?</b>\n\n"
            "Введи своє ім'я, щоб ми могли оформити запис.",
            reply_markup=cancel_keyboard,
            parse_mode="HTML"
        )
        await state.set_state(Booking.name)
    else:
        await message.answer(
            "⚠️ Будь ласка, обери час із доступних варіантів."
        )


@dp.message(Booking.name)
async def get_name(message: Message, state: FSMContext):
    if message.text is None:
        await message.answer(
            "⚠️ Це не зовсім схоже на ім'я.\n"
            "Будь ласка, введи його текстом."
        )
        return
    await state.update_data(name=message.text)
    await message.answer(
        "📞 <b>ТВІЙ КОНТАКТНИЙ НОМЕР</b>\n\n"
        "Введи номер телефону, за яким ми зможемо зв'язатися з тобою.",
        parse_mode="HTML"
    )
    await state.set_state(Booking.phone)


@dp.message(Booking.phone)
async def get_phone(message: Message, state: FSMContext):
    if message.text is None:
        await message.answer(
            "⚠️ Це не зовсім схоже на номер телефону.\n"
            "Будь ласка, введи номер текстом."
        )
        return
    phone = message.text.strip()
    digits = phone.replace('+', '')
    if digits.isdigit() and 10 <= len(digits) <= 13:
        await state.update_data(phone=phone)
        await message.answer(
            "💬 <b>Є ЩО ДОДАТИ?</b>\n\n"
            "Можеш залишити коментар до запису: "
            "побажання щодо стрижки або іншу важливу інформацію.\n\n"
            "Якщо коментаря немає — напиши «Немає».",
            parse_mode="HTML"
        )
        await state.set_state(Booking.comment)
    else:
        await message.answer(
            "⚠️ Схоже, номер введено неправильно.\n\n"
            "Спробуй ще раз у форматі +380XXXXXXXXX."
        )


@dp.message(Booking.comment)
async def get_comment(message: Message, state: FSMContext):
    if message.text is None:
        await message.answer(
            "⚠️ Будь ласка, напиши коментар текстом."
        )
        return
    await state.update_data(comment=message.text)
    await state.update_data(user_id=message.from_user.id)
    data = await state.get_data()
    client_id = data['user_id']
    applications = load_booking()
    applications.append(data)
    save_booking(applications)

    user_request = (
        "🖤 <b>ДЯКУЄМО ЗА ТВОЮ ДОВІРУ!</b>\n\n"
        "Твоя заявка на запис прийнята.\n"
        "Перевір деталі візиту:\n\n"
        f"✂️ <b>Послуга:</b> {data['service']}\n"
        f"📅 <b>Дата:</b> {data['date']}\n"
        f"🕒 <b>Час:</b> {data['time']}\n"
        f"👤 <b>Ім'я:</b> {html.escape(data['name'])}\n"
        f"📞 <b>Телефон:</b> {html.escape(data['phone'])}\n"
        f"💬 <b>Коментар:</b> {html.escape(data['comment'])}\n\n"
        "🤝 До зустрічі в NOIR BARBER!\n"
        "Твій стиль починається тут."
    )

    user_request_new = (
        "🔔 <b>НОВА ЗАЯВКА NOIR BARBER</b>\n\n"
        f"✂️ <b>Послуга:</b> {data['service']}\n"
        f"📅 <b>Дата:</b> {data['date']}\n"
        f"🕒 <b>Час:</b> {data['time']}\n"
        f"👤 <b>Ім'я:</b> {html.escape(data['name'])}\n"
        f"📞 <b>Телефон:</b> {html.escape(data['phone'])}\n"
        f"💬 <b>Коментар:</b> {html.escape(data['comment'])}\n"
        f'🔗 <a href="tg://user?id={client_id}">Написати клієнту</a>'
    )

    await message.answer(
        user_request,
        reply_markup=main_keyboard,
        parse_mode="HTML"
    )
    await bot.send_message(
        ADMIN_ID,
        user_request_new,
        parse_mode="HTML"
    )

    await state.clear()


def get_free_times(date_text):
    bookings = load_booking()
    busy = []
    for b in bookings:
        if b['date'] == date_text:
            busy.append(b['time'])
    free = []
    for t in times:
        if t not in busy:
            free.append(t)
    return free


@dp.message(F.text == 'Контакти')
async def contacts_handler(message: Message, state: FSMContext):
    await message.answer(
        "📍 <b>КОНТАКТИ NOIR BARBER</b>\n\n"
        "Ми завжди раді бачити тебе!\n\n"
        "📍 <b>Адреса:</b> м. Київ, вул. Прикладна, 12\n\n"
        "📞 <b>Телефон:</b> +380 00 000 00 00\n\n"
        "🕒 <b>Графік роботи:</b>\n"
        "Пн-Сб: 10:00-18:00 / Нд: вихідний\n\n"
        "📸 <b>Instagram:</b> @noir_barber_demo\n\n"
        "💬 Маєш запитання або потрібна допомога із записом?\n\n"
        "Натискай кнопку «Зв'язатися з майстром» — і ми допоможемо!",
        parse_mode="HTML"
    )


@dp.message(F.text == 'Про нас')
async def about_handler(message: Message, state: FSMContext):
    await message.answer(
        "💈 <b>NOIR BARBER — БІЛЬШЕ, НІЖ ПРОСТО СТРИЖКА</b>\n\n"
        "Ми віримо, що стиль починається з деталей.\n\n"
        "NOIR BARBER — це простір чоловічого стилю, "
        "де поєднуються професіоналізм, якість та увага до кожного клієнта.\n\n"
        "Наша мета — не просто зробити стрижку, "
        "а допомогти тобі знайти власний стиль і почуватися впевнено.\n\n"
        "🖤 <b>ЩО ДЛЯ НАС ВАЖЛИВО:</b>\n\n"
        "✂️ Індивідуальний підхід до кожного клієнта.\n"
        "🖤 Якість у кожній деталі.\n"
        "💈 Професійний підхід до роботи.\n"
        "🤝 Комфорт та приємна атмосфера.\n\n"
        "<b>NOIR BARBER — твій стиль. Твої правила.</b>",
        parse_mode="HTML"
    )


@dp.message(F.text == "Зв'язатися з майстром")
async def master_handler(message: Message, state: FSMContext):
    await message.answer(
        "💬 <b>ЗВ'ЯЗОК З МАЙСТРОМ NOIR BARBER</b>\n\n"
        "Маєш запитання, потрібна консультація "
        "або хочеш уточнити деталі запису?\n\n"
        "🤝 Ми завжди готові допомогти!\n\n"
        "📞 <b>Телефон:</b> +380 00 000 00 00\n"
        "📸 <b>Instagram:</b> @noir_barber_demo\n\n"
        "🖤 Напиши нам або зателефонуй — "
        "і ми з радістю відповімо на всі твої запитання!",
        parse_mode="HTML"
    )


@dp.message(F.text == 'Мої записи')
async def my_bookings_handler(message: Message):
    bookings = load_booking()
    mine = []
    for b in bookings:
        if b.get('user_id') == message.from_user.id:
            mine.append(b)
    if not mine:
        await message.answer('У тебе ще нема записів 🙂')
        return
    await message.answer('📋 <b>Твої записи:</b>', parse_mode='HTML')
    for b in mine:
        button = InlineKeyboardButton(
            text='❌ Скасувати запис',
            callback_data=f"cancel_{b['date']}_{b['time']}"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[[button]])
        await message.answer(
            f"✂️ {b['service']}\n📅 {b['date']} о {b['time']}",
            reply_markup=kb
        )

@dp.callback_query(F.data.startswith('cancel_'))
async def cancel_booking_handler(callback: CallbackQuery):
    parts = callback.data.split('_')
    date_text = parts[1]
    time_text = parts[2]
    bookings = load_booking()
    new_bookings = []
    found = False
    for b in bookings:
        if (b['date'] == date_text and b['time'] == time_text
                and b.get('user_id') == callback.from_user.id):
            found = True
        else:
            new_bookings.append(b)
    if not found:
        await callback.answer('Цей запис уже скасовано', show_alert=True)
        return
    save_booking(new_bookings)
    await callback.message.edit_text(f'✅ Запис на {date_text} о {time_text} скасовано')
    await bot.send_message(ADMIN_ID, f'❌ Клієнт скасував запис: {date_text} о {time_text}')
    await callback.answer()


def get_visit_datetime(b):
    now = datetime.now()
    visit = datetime.strptime(f"{b['date']}.{now.year} {b['time']}", '%d.%m.%Y %H:%M')
    if visit < now - timedelta(days=180):
        visit = visit.replace(year=now.year + 1)
    return visit

def remove_past_bookings():
    now = datetime.now()
    bookings = load_booking()
    actual = []
    for b in bookings:
        if get_visit_datetime(b) > now:
            actual.append(b)
    if len(actual) != len(bookings):
        save_booking(actual)

async def reminder_loop():
    while True:
        try:
            now = datetime.now()
            due = []
            for b in load_booking():
                if b.get('reminded') or not b.get('user_id'):
                    continue
                left = get_visit_datetime(b) - now
                if timedelta(0) < left <= timedelta(minutes=REMINDER_MINUTES):
                    due.append(b)
            sent = []
            for b in due:
                try:
                    await bot.send_message(
                        b['user_id'],
                        f"⏰ <b>Нагадування!</b>\n\n"
                        f"Сьогодні о <b>{b['time']}</b> у тебе запис:\n"
                        f"✂️ {b['service']}\n\n"
                        "🖤 Чекаємо на тебе в NOIR BARBER!",
                        parse_mode="HTML"
                    )
                except Exception as e:
                    print('Не вдалося надіслати нагадування:', e)
                sent.append(b)
            if sent:
                fresh = load_booking()
                for f in fresh:
                    for b in sent:
                        if (f['date'] == b['date'] and f['time'] == b['time']
                                and f.get('user_id') == b['user_id']):
                            f['reminded'] = True
                save_booking(fresh)
        except Exception as e:
            print('Помилка в reminder_loop:', e)
        await asyncio.sleep(60)


async def main():
    reminder_task = asyncio.create_task(reminder_loop())
    await dp.start_polling(bot)


asyncio.run(main())