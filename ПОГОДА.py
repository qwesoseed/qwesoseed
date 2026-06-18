import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import aiohttp
import json

BOT_TOKEN = "8373910367:AAH-S1oSJzExK-JJmWdpi2kxny0O_8mF2S0"
WEATHER_API_KEY = "ee0298ba873ca933b01e9280b36b49a9"

CITIES = ["Казань", "Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург"]

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Казань"), KeyboardButton(text="Москва")],
            [KeyboardButton(text="Санкт-Петербург"), KeyboardButton(text="Новосибирск")],
            [KeyboardButton(text=" Погода сейчас"), KeyboardButton(text="📅 Прогноз на 5 дней")],
            [KeyboardButton(text=" Помощь")]
        ],
        resize_keyboard=True
    )
    return keyboard


def get_cities_keyboard():
    """Клавиатура с городами"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
                     [KeyboardButton(text=city) for city in CITIES[i:i + 2]]
                     for i in range(0, len(CITIES), 2)
                 ] + [[KeyboardButton(text=" Назад")]],
        resize_keyboard=True
    )
    return keyboard


class WeatherState(StatesGroup):
    waiting_for_city = State()
    waiting_for_forecast = State()


async def get_weather_now(city):
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                data = await response.json()

                if data.get("cod") != 200:
                    return None, f" Город '{city}' не найден."

                temp = data["main"]["temp"]
                feels_like = data["main"]["feels_like"]
                humidity = data["main"]["humidity"]
                pressure = data["main"]["pressure"]
                wind_speed = data["wind"]["speed"]
                description = data["weather"][0]["description"]

                sunrise = datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M")
                sunset = datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M")

                forecast = (
                    f" **{city}**\n"
                    f" Сейчас {datetime.now().strftime('%H:%M')}\n"
                    f"━━━━━━━━━━━━━━━━\n"
                    f" Температура: {temp:.1f}°C\n"
                    f" Ощущается как: {feels_like:.1f}°C\n"
                    f" Влажность: {humidity}%\n"
                    f" Ветер: {wind_speed:.1f} м/с\n"
                    f" {description.capitalize()}\n"
                    f" Давление: {pressure} гПа\n"
                    f" Рассвет: {sunrise}\n"
                    f" Закат: {sunset}"
                )
                return forecast, None
    except Exception as e:
        return None, f" Ошибка: {str(e)}"


async def get_weather_forecast(city, days=5):
    """Получение прогноза на несколько дней"""
    try:
        cnt = min(days * 8, 40)
        url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru&cnt={cnt}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                data = await response.json()

                if data.get("cod") != "200":
                    return None, f" Город '{city}' не найден."

                forecast_text = f" **Прогноз погоды для {city}**\n"
                forecast_text += f" На {days} дней\n"
                forecast_text += "━━━━━━━━━━━━━━━━\n"


                current_date = None
                day_forecast = []

                for item in data["list"]:
                    dt = item["dt_txt"]
                    date_part = dt.split()[0]
                    time_part = dt.split()[1][:5]
                    temp = item["main"]["temp"]
                    feels_like = item["main"]["feels_like"]
                    description = item["weather"][0]["description"]
                    wind_speed = item["wind"]["speed"]

                    if current_date is None:
                        current_date = date_part

                    if date_part != current_date:
                        if day_forecast:
                            forecast_text += f" **{current_date}**\n"
                            for f in day_forecast[:4]:
                                forecast_text += f"  {f}\n"
                            forecast_text += "━━━━━━━━━━━━━━━━\n"
                        day_forecast = []
                        current_date = date_part

                    day_forecast.append(
                        f"{time_part} 🌡 {temp:.1f}°C ☁️ {description.capitalize()}"
                    )


                if day_forecast:
                    forecast_text += f" **{current_date}**\n"
                    for f in day_forecast[:4]:
                        forecast_text += f"  {f}\n"

                return forecast_text, None
    except Exception as e:
        return None, f" Ошибка: {str(e)}"



@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        " Привет! Я бот погоды.\n\n"
        " Доступные города: Казань, Москва, Санкт-Петербург, Новосибирск, Екатеринбург\n"
        " Нажми 'Погода сейчас' или выбери город\n"
        " Нажми 'Прогноз на 5 дней' для прогноза\n"
        " Нажми 'Помощь' для справки",
        reply_markup=get_main_keyboard()
    )


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    help_text = (
            " **Доступные команды:**\n\n"
            "/start - Запустить бота\n"
            "/help - Эта справка\n"
            "/weather <город> - Погода сейчас\n"
            "/forecast <город> - Прогноз на 5 дней\n"
            "/cities - Список доступных городов\n\n"
            " **Кнопки:**\n"
            "• Выбери город для быстрого просмотра\n"
            "• 'Погода сейчас' - текущая погода\n"
            "• 'Прогноз на 5 дней' - прогноз\n\n"
            "🌆 **Доступные города:**\n" + ", ".join(CITIES)
    )
    await message.answer(help_text, parse_mode="Markdown")


@dp.message(Command("cities"))
async def cmd_cities(message: types.Message):
    await message.answer(
        f" **Доступные города:**\n\n" + "\n".join(f"• {city}" for city in CITIES),
        parse_mode="Markdown"
    )


@dp.message(Command("weather"))
async def cmd_weather(message: types.Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(" Напиши: /weather <город>\nНапример: /weather Казань")
        return

    city = args[1]
    await message.answer(f" Получаю погоду для {city}...")
    forecast, error = await get_weather_now(city)

    if error:
        await message.answer(error)
    else:
        await message.answer(forecast, parse_mode="Markdown")


@dp.message(Command("forecast"))
async def cmd_forecast(message: types.Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(" Напиши: /forecast <город>\nНапример: /forecast Казань")
        return

    city = args[1]
    await message.answer(f" Получаю прогноз для {city}...")
    forecast, error = await get_weather_forecast(city, 5)

    if error:
        await message.answer(error)
    else:
        await message.answer(forecast, parse_mode="Markdown")




@dp.message(F.text)
async def handle_text(message: types.Message, state: FSMContext):
    text = message.text.strip()


    if text == " Назад":
        await message.answer(" Возвращаюсь в главное меню", reply_markup=get_main_keyboard())
        return


    if text == " Помощь":
        await cmd_help(message)
        return


    if text == " Погода сейчас":
        await message.answer(
            " Выбери город:",
            reply_markup=get_cities_keyboard()
        )
        return

    if text == " Прогноз на 5 дней":
        await message.answer(
            " Выбери город для прогноза:",
            reply_markup=get_cities_keyboard()
        )
        return
    if text in CITIES:
        await message.answer(f" Получаю данные для {text}...")
        forecast, error = await get_weather_now(text)
        if error:
            await message.answer(error)
        else:
            await message.answer(forecast, parse_mode="Markdown")

        inline_keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=" Обновить", callback_data=f"update_{text}"),
                    InlineKeyboardButton(text=" Прогноз", callback_data=f"forecast_{text}")
                ]
            ]
        )
        await message.answer(
            " Что дальше?",
            reply_markup=inline_keyboard
        )
        return

    if text.lower() in [c.lower() for c in CITIES]:
        city = next(c for c in CITIES if c.lower() == text.lower())
        await message.answer(f"⏳ Получаю погоду для {city}...")
        forecast, error = await get_weather_now(city)
        if error:
            await message.answer(error)
        else:
            await message.answer(forecast, parse_mode="Markdown")
    else:
        await message.answer(
            f" Я не знаю город '{text}'\n\n"
            f"Доступны: {', '.join(CITIES)}\n"
            "Нажми на кнопку с городом или напиши правильно.",
            reply_markup=get_main_keyboard()
        )


@dp.callback_query()
async def handle_callback(callback: types.CallbackQuery):
    data = callback.data

    if data.startswith("update_"):
        city = data.replace("update_", "")
        await callback.message.answer(f" Обновляю данные для {city}...")
        forecast, error = await get_weather_now(city)
        if error:
            await callback.message.answer(error)
        else:
            await callback.message.answer(forecast, parse_mode="Markdown")
        await callback.answer()

    elif data.startswith("forecast_"):
        city = data.replace("forecast_", "")
        await callback.message.answer(f" Получаю прогноз для {city}...")
        forecast, error = await get_weather_forecast(city, 5)
        if error:
            await callback.message.answer(error)
        else:
            await callback.message.answer(forecast, parse_mode="Markdown")
        await callback.answer()

async def main():
    print(" Бот запущен...")
    print(f" Доступные города: {', '.join(CITIES)}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())