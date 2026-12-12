"""Runner do resumo semanal de jardinagem (Sábados às 10h) enviado ao Bot Telegram Minha Casa."""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from minha_casa.bot.telegram_format import markdown_to_telegram_html, strip_markdown_plain  # noqa: E402
from minha_casa.core.config import load_settings  # noqa: E402
from minha_casa.core.db import MinhaCasaDB  # noqa: E402
from minha_casa.core.garden_schedule import (  # noqa: E402
    build_saturday_digest_keyboard,
    build_saturday_garden_digest,
    fetch_floripa_weather,
)


async def send_saturday_garden_digest(dry_run: bool = False) -> int:
    """Monta e envia o resumo de sábado às 10h ao chat principal do Telegram (ou imprime em --dry-run)."""
    settings = load_settings()
    db = MinhaCasaDB(settings.db_path)
    now = datetime.now()
    weather = fetch_floripa_weather()
    low_supplies = [s["name"] for s in db.list_garden_supplies(status="low")]
    recent_logs = db.list_garden_care_logs(limit=5)
    raw_text = build_saturday_garden_digest(
        reference_date=now,
        weather=weather,
        low_supplies=low_supplies,
        recent_care_logs=recent_logs,
    )

    if dry_run:
        print(raw_text)
        return 0

    if not settings.bot_token or settings.bot_token == "seu_token_do_botfather_aqui":
        print("AVISO: MINHA_CASA_BOT_TOKEN não configurado; envio do resumo ignorado.")
        return 0

    primary_chat = db.get_primary_chat()
    if not primary_chat:
        print("AVISO: Nenhum chat principal registrado ainda (envie /start no bot primeiro).")
        return 0

    from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup

    bot = Bot(token=settings.bot_token)
    chat_id = int(primary_chat["chat_id"])
    thread_id = primary_chat.get("thread_id")
    rows = [
        [
            InlineKeyboardButton(btn["text"], callback_data=btn["callback_data"])
            for btn in row
        ]
        for row in build_saturday_digest_keyboard(now.strftime("%Y%m%d"))
    ]
    send_kwargs: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": markdown_to_telegram_html(raw_text),
        "parse_mode": "HTML",
        "reply_markup": InlineKeyboardMarkup(rows),
    }
    if thread_id is not None:
        send_kwargs["message_thread_id"] = int(thread_id)

    try:
        await bot.send_message(**send_kwargs)
    except Exception:
        send_kwargs["text"] = strip_markdown_plain(raw_text)
        send_kwargs.pop("parse_mode", None)
        await bot.send_message(**send_kwargs)

    print(f"OK: Resumo de jardim de sábado enviado para o chat {chat_id}.")
    return 0


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Interpreta os argumentos CLI do runner de avisos semanais do jardim."""
    parser = argparse.ArgumentParser(
        description="Envia o resumo semanal de jardinagem (Sábado 10h) no Telegram."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Apenas imprime o resumo gerado sem enviar ao Telegram.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI do resumo semanal de sábado às 10h."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    return asyncio.run(send_saturday_garden_digest(dry_run=args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
