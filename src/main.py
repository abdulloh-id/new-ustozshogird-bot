import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart
from dotenv import load_dotenv

# 1. Load environment variables from .env file
load_dotenv()

# 2. Setup basic logging so we can see what the bot is doing in the terminal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 3. Get credentials from .env
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = os.getenv("ADMIN_IDS", "").split(",")
CHANNEL_MAIN_ID = os.getenv("CHANNEL_MAIN_ID")
CHANNEL_SOHALAR_ID = os.getenv("CHANNEL_SOHALAR_ID")

# 4. Initialize Bot and Dispatcher (aiogram 3)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ==========================================
# HANDLERS
# ==========================================

@dp.message(CommandStart())
async def command_start_handler(message: types.Message) -> None:
    """
    This handler receives messages with `/start` command
    """
    await message.answer(
        "Assalomu alaykum! UstozShogird e'lon botiga xush kelibsiz. 🚀\n"
        "Bot muvaffaqiyatli ishga tushdi."
    )

@dp.message(Command("test_channels"))
async def test_channels_handler(message: types.Message) -> None:
    """
    Admin command to verify the bot can post to both test channels.
    """
    # Security check: only allow admins to use this command
    if str(message.from_user.id) not in ADMIN_IDS:
        return await message.answer("Bu buyruqdan faqat adminlar foydalanishi mumkin.")

    logger.info(f"Admin {message.from_user.id} is testing channel connections...")

    try:
        # Send test message to Main Channel
        await bot.send_message(
            CHANNEL_MAIN_ID,
            "✅ Test: UstozShogird kanaliga ulanish muvaffaqiyatli!"
        )

        # Send test message to Sohalar Channel
        await bot.send_message(
            CHANNEL_SOHALAR_ID,
            "✅ Test: UstozShogirdSohalar kanaliga ulanish muvaffaqiyatli!"
        )

        # Notify the admin in the private chat
        await message.answer("🎉 Ikkala kanalga ham test xabari muvaffaqiyatli yuborildi!")

    except Exception as e:
        logger.error(f"Failed to send message to channel: {e}")
        await message.answer(f"❌ Xatolik yuz berdi: {e}\n(Bot kanallarga admin qilib qo'shilganini tekshiring)")

# ==========================================
# MAIN EXECUTION
# ==========================================

async def main() -> None:
    logger.info("Starting UstozShogird Bot...")
    # Start polling. The bot will listen for updates from Telegram.
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        # Run the asyncio event loop
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped by user.")
