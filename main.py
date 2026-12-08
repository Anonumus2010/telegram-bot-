"""Telegram-бот на aiogram 3: меню + редиректы. Готов к деплою на Render."""
import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, Message, ReplyKeyboardMarkup,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

# ─────────────── Конфиг ───────────────
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не задан")

BASE_URL = os.getenv("WEBHOOK_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET") or None
PORT = int(os.getenv("PORT", "10000"))
USE_WEBHOOK = BASE_URL is not None
WEBHOOK_URL = f"{BASE_URL.rstrip('/')}{WEBHOOK_PATH}" if BASE_URL else None

# ─────────────── Ссылки ───────────────
URL_PROFILE = "https://t.me/siIencov"
URL_INFO = "https://t.me/siIencov"
URL_SUPPORT = "https://t.me/siIencov"

# ─────────────── Клавиатуры ───────────────
BTN_PROFILE, BTN_INFO, BTN_SUPPORT = "👤 Профиль", "ℹ️ Информация", "🆘 Поддержка"

main_menu = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text=t)] for t in (BTN_PROFILE, BTN_INFO, BTN_SUPPORT)],
    resize_keyboard=True,
    input_field_placeholder="Выберите пункт меню…",
)


def back_kb(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Открыть ссылку", url=url)],
        [InlineKeyboardButton(text="◀️ Назад в меню", callback_data="back:menu")],
    ])


# ─────────────── Роутер ───────────────
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"Привет, <b>{message.from_user.full_name}</b>! 👋\n\n"
        "Выберите пункт меню ниже 👇",
        reply_markup=main_menu,
    )


@dp.message(F.text == BTN_PROFILE)
async def on_profile(message: Message) -> None:
    await message.answer(
        "👤 <b>Профиль</b>\n\nНажмите кнопку ниже 👇", reply_markup=back_kb(URL_PROFILE),
    )


@dp.message(F.text == BTN_INFO)
async def on_info(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Информация</b>\n\nНажмите кнопку ниже 👇", reply_markup=back_kb(URL_INFO),
    )


@dp.message(F.text == BTN_SUPPORT)
async def on_support(message: Message) -> None:
    await message.answer(
        "🆘 <b>Поддержка</b>\n\nНажмите кнопку ниже 👇", reply_markup=back_kb(URL_SUPPORT),
    )


@dp.callback_query(F.data == "back:menu")
async def on_back(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🏠 <b>Главное меню</b>\n\nВыберите пункт меню ниже 👇",
        reply_markup=None,
    )
    await callback.answer()


@dp.message()
async def fallback(message: Message) -> None:
    await message.answer("Пользуйтесь кнопками меню 👇", reply_markup=main_menu)


# ─────────────── Запуск ───────────────
async def run_webhook(bot: Bot) -> None:
    await bot.set_webhook(WEBHOOK_URL, secret_token=WEBHOOK_SECRET, drop_pending_updates=True)
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(
        app, path=WEBHOOK_PATH,
    )
    setup_application(app, dp, bot=bot)
    app.router.add_get("/healthz", lambda _: web.Response(text="ok"))

    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host="0.0.0.0", port=PORT).start()
    logging.info("Webhook слушает :%s%s", PORT, WEBHOOK_PATH)
    try:
        await asyncio.Event().wait()
    finally:
        await bot.delete_webhook()
        await runner.cleanup()


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    if USE_WEBHOOK:
        await run_webhook(bot)
    else:
        logging.info("Polling-режим (локально)")
        await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
