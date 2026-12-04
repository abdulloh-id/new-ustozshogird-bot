# src/main.py
import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart

from new_ustozshogird_bot.config import ConfigError, get_config, reload_config

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _build_bot_and_dp() -> tuple[Bot, Dispatcher]:
    cfg = get_config()
    bot = Bot(token=cfg.bot_token)
    dp = Dispatcher()
    _register_handlers(dp, bot, cfg)
    return bot, dp


def _register_handlers(dp: Dispatcher, bot: Bot, cfg) -> None:
    # --- /start ---
    @dp.message(CommandStart())
    async def command_start(message: types.Message) -> None:
        direction_list = "\n".join(
            f"• {d.title}" for d in cfg.directions.values()
        )
        await message.answer(
            "Assalomu alaykum! UstozShogird e'lon botiga xush kelibsiz. 🚀\n\n"
            f"Yo'nalishlar soni: {len(cfg.directions)}\n{direction_list}\n\n"
            "Bot muvaffaqiyatli ishga tushdi. Config yuklandi ✅"
        )

    # --- /test_channels ---
    @dp.message(Command("test_channels"))
    async def test_channels(message: types.Message) -> None:
        if message.from_user.id not in cfg.admin_ids:
            return await message.answer("Bu buyruqdan faqat adminlar foydalanishi mumkin.")
        try:
            await bot.send_message(cfg.channel_main_id, "✅ Test: UstozShogird kanali ishlayapti!")
            await bot.send_message(cfg.channel_sohalar_id, "✅ Test: UstozShogirdSohalar kanali ishlayapti!")
            await message.answer("🎉 Ikkala kanalga ham test xabari yuborildi!")
        except Exception as e:
            await message.answer(f"❌ Xatolik: {e}")

    # --- /reload_config (admin only) ---
    @dp.message(Command("reload_config"))
    async def reload_cfg(message: types.Message) -> None:
        if message.from_user.id not in cfg.admin_ids:
            return await message.answer("Bu buyruqdan faqat adminlar foydalanishi mumkin.")
        try:
            new_cfg = reload_config()
            # NOTE: bot instance keeps old token; for real reload you'd restart.
            # But directions/remove_words/routing are now updated.
            await message.answer(
                f"✅ Config qayta yuklandi!\n"
                f"Yo'nalishlar: {len(new_cfg.directions)}\n"
                f"Remove words: {len(new_cfg.remove_words)}\n"
                f"Routing qoidalari: {len(new_cfg.routing_rules)}"
            )
        except ConfigError as e:
            await message.answer(f"❌ Config xatosi: {e}")

    # --- /config_info (admin only, shows loaded config summary) ---
    @dp.message(Command("config_info"))
    async def config_info(message: types.Message) -> None:
        if message.from_user.id not in cfg.admin_ids:
            return
        lines = ["📋 YUKLANGAN CONFIG:", ""]
        lines.append(f"Yo'nalishlar ({len(cfg.directions)}):")
        for key, d in cfg.directions.items():
            lines.append(f"  • {key}: {d.title} (#{d.hashtag}, {len(d.fields)} maydon, profile={d.profile_type})")
        lines.append("")
        lines.append(f"Remove words: {len(cfg.remove_words)} ta")
        lines.append(f"Routing qoidalari: {len(cfg.routing_rules)} ta")
        for r in cfg.routing_rules:
            lines.append(f"  • {r.kind}: {', '.join(r.values)}")
        await message.answer("\n".join(lines))


async def main() -> None:
    logger.info("Starting UstozShogird Bot...")
    bot, dp = _build_bot_and_dp()
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except ConfigError as e:
        logger.error(f"❌ Config xatosi, bot ishga tushmadi: {e}")
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot to'xtatildi.")
