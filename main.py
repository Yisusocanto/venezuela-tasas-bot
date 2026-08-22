import logging
import os
from datetime import date, datetime, timedelta, timezone
from enum import Enum
from html import escape

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonCommands,
    Update,
)
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
API_URL = os.getenv("API_URL", "")
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.WARNING
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


class Currency(BaseModel):
    code: str
    name: str


class CurrencyRate(BaseModel):
    exchangeRate: float
    creationDate: date
    currency: Currency


class RatesResponse(BaseModel):
    dolar: CurrencyRate
    euro: CurrencyRate
    lira: CurrencyRate
    rublo: CurrencyRate


class CurrencyOptions(str, Enum):
    all = "all"
    dolar = "dolar"
    euro = "euro"
    lira = "lira"
    rublo = "rublo"


async def get_api_response() -> RatesResponse | None:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_URL}/rates/")
        if response.is_error:
            return None

    return RatesResponse(**response.json())


async def get_currency_rate(
    currency: CurrencyOptions,
) -> CurrencyRate | RatesResponse | None:
    exchange_rates = await get_api_response()
    if not exchange_rates:
        return None

    if currency == CurrencyOptions.all:
        return exchange_rates

    return getattr(exchange_rates, currency)


## Comandos
async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    commands = await _context.bot.get_my_commands()

    username = escape(update.effective_user.username or "")
    text = f"Hola <b>{username}</b>! Este es un bot que te permite consultar las tasas de cambio de diferentes monedas a bolívares según las tasas oficiales del Banco Central de Venezuela\n\n"
    text += "Esta es la lista de los comandos disponibles:\n"
    for c in commands:
        text += f"• <code>/{c.command}</code> — {escape(c.description)}\n"

    await update.message.reply_text(text, parse_mode="HTML")


async def rates(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboards = [
        [InlineKeyboardButton("Todas las tasas", callback_data="all")],
        [
            InlineKeyboardButton("Dolar", callback_data="dolar"),
            InlineKeyboardButton("Euro", callback_data="euro"),
            InlineKeyboardButton("Lira", callback_data="lira"),
            InlineKeyboardButton("Rublo", callback_data="rublo"),
        ],
    ]

    await update.message.reply_text(
        "Elige la moneda que quieres consultar:",
        reply_markup=InlineKeyboardMarkup(keyboards),
        parse_mode="HTML",
    )


async def currency_button(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query.data not in CurrencyOptions or not query.data:
        await query.edit_message_text("<i>Comando incorrecto.</i>", parse_mode="HTML")
        return

    rate = await get_currency_rate(query.data)
    if not rate:
        await query.edit_message_text(
            "<i>Error consultando la tasa de cambio.</i>", parse_mode="HTML"
        )
        return

    await query.answer()

    if isinstance(rate, RatesResponse):
        text = (
            "<b>Tasas de cambio:</b>\n\n"
            f"🇺🇸 <b>Dólar:</b> {rate.dolar.exchangeRate} Bs\n"
            f"🇪🇺 <b>Euro:</b> {rate.euro.exchangeRate} Bs\n"
            f"🇹🇷 <b>Lira:</b> {rate.lira.exchangeRate} Bs\n"
            f"🇷🇺 <b>Rublo:</b> {rate.rublo.exchangeRate} Bs"
        )
        await query.edit_message_text(text=text, parse_mode="HTML")
        return

    currency_names = {
        "dolar": "Dólar",
        "euro": "Euro",
        "lira": "Lira",
        "rublo": "Rublo",
    }
    name = currency_names.get(query.data, query.data)
    await query.edit_message_text(
        text=f"<b>Tasa del {name}:</b> {rate.exchangeRate} Bs",
        parse_mode="HTML",
    )


async def daily_message(context: ContextTypes.DEFAULT_TYPE):
    job = context.job

    rates = await get_currency_rate(CurrencyOptions.all)
    if isinstance(rates, RatesResponse):
        text = (
            "<b>Tasas de cambio:</b>\n\n"
            f"🇺🇸 <b>Dólar:</b> {rates.dolar.exchangeRate} Bs\n"
            f"🇪🇺 <b>Euro:</b> {rates.euro.exchangeRate} Bs\n"
            f"🇹🇷 <b>Lira:</b> {rates.lira.exchangeRate} Bs\n"
            f"🇷🇺 <b>Rublo:</b> {rates.rublo.exchangeRate} Bs"
        )

    await context.bot.send_message(chat_id=job.chat_id, text=text)


async def remove_jobs(name: str, context: ContextTypes.DEFAULT_TYPE) -> bool:
    current_jobs = context.job_queue.get_jobs_by_name(name)
    if not current_jobs:
        return False
    for j in current_jobs:
        j.schedule_removal()

    return True


async def set_daily_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_message.chat_id

    try:
        jobs_removed = await remove_jobs(chat_id, context)
        ve_timezone = timezone(timedelta(hours=-4))
        ve_time = datetime.now(ve_timezone).time(hour=10)
        context.job_queue.run_daily(
            callback=daily_message, time=ve_time, chat_id=chat_id, name=str(chat_id)
        )
        await update.message.reply_text("Recordatorio registrado exitosamente.")
    except ValueError as e:
        logger.error(e)
        await update.message.reply_text("Error configurando el recordatorio.")


async def post_init(app: Application):
    await app.bot.set_my_commands(
        [
            BotCommand("start", description="Comienza el chat"),
            BotCommand("help", description="Ayuda"),
            BotCommand("rates", description="Retorna todas las tasas de cambio"),
        ]
    )

    await app.bot.set_chat_menu_button(menu_button=MenuButtonCommands())


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("rates", rates))
    app.add_handler(CallbackQueryHandler(currency_button))

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
