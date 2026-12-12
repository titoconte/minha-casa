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
    is_first_saturday_of_month,
)


async def send_saturday_garden_digest(dry_run: bool = False, force: bool = False) -> int:
    """Monta e envia o aviso de sábado 10h com idempotência diária e resumo mensal no 1º sábado."""
    settings = load_settings()
    db = MinhaCasaDB(settings.db_path)
    now = datetime.now()
    date_slug = now.strftime("%Y%m%d")
    is_monthly = is_first_saturday_of_month(now)

    if not dry_run and not force and db.has_garden_digest_run(date_slug):
        print(f"AVISO: Aviso de jardim para {date_slug} já foi enviado hoje (use --force para reenviar).")
        return 0

    weather = fetch_floripa_weather()
    low_supplies = [s["name"] for s in db.list_garden_supplies(status="low")]
    recent_logs = db.list_garden_care_logs(limit=5)
    raw_text = build_saturday_garden_digest(
        reference_date=now,
        weather=weather,
        low_supplies=low_supplies,
        recent_care_logs=recent_logs,
        include_monthly_summary=is_monthly,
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

    db.record_garden_digest_run(date_slug=date_slug, is_monthly=is_monthly)
    mode_label = "1º sábado (com resumo mensal)" if is_monthly else "sábado curto"
    print(f"OK: Aviso de jardim ({mode_label}) enviado para o chat {chat_id}.")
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
    parser.add_argument(
        "--force",
        action="store_true",
        help="Força o reenvio mesmo que o aviso já tenha sido registrado hoje.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI do resumo semanal de sábado às 10h."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    return asyncio.run(send_saturday_garden_digest(dry_run=args.dry_run, force=args.force))


if __name__ == "__main__":
    raise SystemExit(main())
