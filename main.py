import logging
import os
from html import escape

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonCommands,
    Update,
)
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from handle_database import create_sub, delete_sub, get_all_subscribers
from schemas import CurrencyOptions
from service import get_currency_rate, get_rates
from utils import get_time

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.WARNING
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


## Comandos
async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    """Welcome and start command"""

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
            InlineKeyboardButton("🇺🇸 Dólar", callback_data="dolar"),
            InlineKeyboardButton("🇪🇺 Euro", callback_data="euro"),
            InlineKeyboardButton("🇹🇷 Lira", callback_data="lira"),
            InlineKeyboardButton("🇷🇺 Rublo", callback_data="rublo"),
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

    if query.data == CurrencyOptions.all:
        rates = await get_rates()
        if not rates:
            await query.edit_message_text(
                "<i>Error consultando la tasa de cambio.</i>", parse_mode="HTML"
            )
            return

        text = (
            "<b>Tasas de cambio:</b>\n\n"
            f"🇺🇸 <b>Dólar:</b> {rates.dolar.exchangeRate} Bs\n"
            f"🇪🇺 <b>Euro:</b> {rates.euro.exchangeRate} Bs\n"
            f"🇹🇷 <b>Lira:</b> {rates.lira.exchangeRate} Bs\n"
            f"🇷🇺 <b>Rublo:</b> {rates.rublo.exchangeRate} Bs"
        )
        await query.answer()
        await query.edit_message_text(text=text, parse_mode="HTML")
        return

    rate = await get_currency_rate(query.data)
    if not rate:
        await query.edit_message_text(
            "<i>Error consultando la tasa de cambio.</i>", parse_mode="HTML"
        )
        return

    await query.answer()
    await query.edit_message_text(
        text=f"<b>Tasa del {rate.currency.name}:</b> {rate.exchangeRate} Bs",
        parse_mode="HTML",
    )


async def daily_message(context: ContextTypes.DEFAULT_TYPE):
    job = context.job

    exchange_rates = await get_rates()
    if not exchange_rates:
        return

    text = (
        "<b>Tasas de cambio:</b>\n\n"
        f"🇺🇸 <b>Dólar:</b> {exchange_rates.dolar.exchangeRate} Bs\n"
        f"🇪🇺 <b>Euro:</b> {exchange_rates.euro.exchangeRate} Bs\n"
        f"🇹🇷 <b>Lira:</b> {exchange_rates.lira.exchangeRate} Bs\n"
        f"🇷🇺 <b>Rublo:</b> {exchange_rates.rublo.exchangeRate} Bs"
    )

    await context.bot.send_message(chat_id=job.chat_id, text=text, parse_mode="HTML")


async def remove_jobs(name: str, context: ContextTypes.DEFAULT_TYPE) -> bool:
    current_jobs = context.job_queue.get_jobs_by_name(name)
    if not current_jobs:
        return False
    for j in current_jobs:
        j.schedule_removal()

    return True


async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_message.chat_id
    try:
        await remove_jobs(str(chat_id), context)
        await delete_sub(chat_id)
        ve_time = get_time()
        context.job_queue.run_daily(
            callback=daily_message, time=ve_time, chat_id=chat_id, name=str(chat_id)
        )
        # Create the record in the DB
        await create_sub(chat_id)

        await update.message.reply_text(
            "Recordatorio registrado exitosamente. Las notificaciones se enviaran todos los dias a las 8:00 AM"
        )
    except Exception as e:
        logger.error(e)
        await update.message.reply_text("Error configurando el recordatorio.")


async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_message.chat_id
    try:
        await remove_jobs(str(chat_id), context)
        await delete_sub(chat_id)
        await update.message.reply_text(
            "Desuscrito exitosamente, ya no te llegaran notificaciones diarias."
        )
    except Exception as e:
        logger.error(e)
        await update.message.reply_text("Error al desuscribirte.")


async def post_init(app: Application):
    subscribers = await get_all_subscribers()
    ve_time = get_time()
    for sub in subscribers:
        app.job_queue.run_daily(
            daily_message, time=ve_time, chat_id=sub.chat_id, name=str(sub.chat_id)
        )

    await app.bot.set_my_commands(
        [
            BotCommand("start", description="Comienza el chat"),
            BotCommand("help", description="Ayuda"),
            BotCommand("rates", description="Retorna todas las tasas de cambio"),
            BotCommand(
                "subscribe",
                description="Subscribirse a notificaciones diarias de las tasas de cambio.",
            ),
            BotCommand(
                "unsubscribe",
                description="Desuscribirse de las notificaciones diarias.",
            ),
        ]
    )

    await app.bot.set_chat_menu_button(menu_button=MenuButtonCommands())


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("rates", rates))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe))
    app.add_handler(CallbackQueryHandler(currency_button))

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
