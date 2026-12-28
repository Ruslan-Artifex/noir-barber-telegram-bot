# NOIR BARBER Bot

A Telegram bot for booking appointments at a barbershop. Customers choose a service, a date and a time, leave their contact details, and the request goes straight to the administrator in Telegram.

> This is a demo project. Contact details inside the bot are fictional.

## Features

- Book an appointment: choose a service, a date and a time. Only free time slots are shown, and Sundays are skipped (day off).
- Leave your name, phone number (validated) and a comment (type "Немає" to skip it).
- View your upcoming bookings and cancel any of them with one tap.
- Get an automatic reminder one hour before the visit (background task).
- The administrator gets a message about every new booking and every cancellation, with a link to the customer's chat.
- Cancel the booking process at any time with the "Скасувати" button.
- Safe handling of user text (HTML is escaped), so special characters do not break the bot.

## Screenshots

<p align="center">
  <img src="screenshots/menu.png" width="220" alt="Menu">
  <img src="screenshots/booking.png" width="220" alt="Booking">
  <img src="screenshots/my_bookings.png" width="220" alt="My bookings">
  <img src="screenshots/admin.png" width="220" alt="Admin message">
</p>

## How to Run

Requires Python 3.10+.

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token. Find your own Telegram ID with [@userinfobot](https://t.me/userinfobot).
2. Create a virtual environment and install the dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   (On Linux/macOS activate it with `source .venv/bin/activate`.)
3. Copy `.env.example` to `.env` and enter your `BOT_TOKEN` and `ADMIN_ID`.
4. Start the bot:
   ```
   python bot.py
   ```

Bookings are saved to `data.json` (created automatically, not stored in the repository).

## Technologies

Python, aiogram 3, FSM (finite state machine), JSON storage, asyncio (including a background reminder task), python-dotenv.

Message texts and styling were designed with the help of AI. The booking logic was written by me.

## Future Improvements

- Migrate storage from JSON to SQLite.
- Split the code into separate modules (handlers, keyboards, states, database).
- Make the comment step optional with a "Skip" button.
- Host the bot so it runs 24/7.