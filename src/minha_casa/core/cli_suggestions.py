"""CLI auxiliar para exportar contexto aos pesquisadores, importar sugestões reais e notificar no Telegram."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from minha_casa.bot.telegram_format import markdown_to_telegram_html, strip_markdown_plain
from minha_casa.core.config import load_settings
from minha_casa.core.db import MinhaCasaDB


def format_suggestion_card_text(suggestion: Dict[str, Any]) -> str:
    """Formata o texto Markdown de um card de sugestão com materiais reais para exibição no Telegram."""
    materials = suggestion.get("materials") or []
    mat_lines: List[str] = []
    for mat in materials[:6]:
        if isinstance(mat, dict):
            name = mat.get("nome") or mat.get("material") or "Material"
            spec = mat.get("especificacao") or mat.get("marca") or ""
            price = mat.get("preco_estimado_brl") or mat.get("faixa_brl") or ""
            store = mat.get("onde_comprar") or ""
            parts = [p for p in (spec, f"R$ {price}" if price else "", store) if p]
            suffix = f" ({' · '.join(parts)})" if parts else ""
            mat_lines.append(f"- **{name}**{suffix}")
        else:
            mat_lines.append(f"- {mat}")

    materials_block = "\n".join(mat_lines) if mat_lines else "- Ver detalhes técnicos no relatório."
    pet_badge = "🐾 100% Pet-Safe (Cães)" if suggestion.get("pet_safe", True) else "⚠️ Atenção Pet-Safety"
    price_min = suggestion.get("estimated_min_brl")
    price_max = suggestion.get("estimated_max_brl")
    price_line = (
        f"R$ {price_min:.0f} – R$ {price_max:.0f}"
        if price_min is not None and price_max is not None
        else "Sob cotação"
    )

    return (
        f"💡 **Sugestão #{suggestion['id']}** · `{suggestion['environment_id']}`\n"
        f"📌 **{suggestion['title']}**\n"
        f"🏷️ **Categoria:** {suggestion['category']} | {pet_badge}\n"
        f"💰 **Faixa estimada:** {price_line}\n\n"
        f"{suggestion['summary']}\n\n"
        f"🧱 **Materiais reais sugeridos:**\n{materials_block}"
    )


def build_suggestion_keyboard(suggestion_id: int) -> List[List[Dict[str, str]]]:
    """Constrói os botões inline padrão de aprovação/curadoria para uma sugestão."""
    return [
        [
            {"text": "✅ Aprovar p/ Sprint", "callback_data": f"sug:approve:{suggestion_id}"},
            {"text": "📌 Salvar Backlog", "callback_data": f"sug:save:{suggestion_id}"},
        ],
        [
            {"text": "🔍 Cotar Fornecedores", "callback_data": f"sug:quote:{suggestion_id}"},
            {"text": "❌ Descartar", "callback_data": f"sug:reject:{suggestion_id}"},
        ],
    ]


def import_suggestions_from_file(db: MinhaCasaDB, json_path: Path) -> Dict[str, int]:
    """Importa uma lista JSON de sugestões com materiais reais para a tabela suggestions do SQLite."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    items = payload if isinstance(payload, list) else payload.get("suggestions", [])
    inserted = 0
    skipped = 0

    for item in items:
        row_id = db.add_suggestion(
            environment_id=str(item.get("environment_id", "jardim-quintal-varanda")),
            category=str(item.get("category", "reforma")),
            title=str(item["title"]),
            summary=str(item.get("summary", "")),
            materials=list(item.get("materials", [])),
            estimated_min_brl=item.get("estimated_min_brl"),
            estimated_max_brl=item.get("estimated_max_brl"),
            pet_safe=bool(item.get("pet_safe", True)),
            source_report=item.get("source_report"),
        )
        if row_id is None:
            skipped += 1
        else:
            inserted += 1

    return {"inserted": inserted, "skipped": skipped}


async def notify_pending_suggestions_telegram(limit: int = 5) -> int:
    """Envia sugestões pendentes ainda não notificadas para o chat principal no Telegram."""
    settings = load_settings()
    if not settings.bot_token or settings.bot_token == "seu_token_do_botfather_aqui":
        print("AVISO: MINHA_CASA_BOT_TOKEN não configurado; notificação Telegram ignorada.")
        return 0

    db = MinhaCasaDB(settings.db_path)
    primary_chat = db.get_primary_chat()
    if not primary_chat:
        print("AVISO: Nenhum chat principal registrado ainda (envie /start no bot primeiro).")
        return 0

    pending = db.list_suggestions(status="pending", only_unnotified=True, limit=limit)
    if not pending:
        print("Nenhuma sugestão pendente nova para notificar.")
        return 0

    from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup

    bot = Bot(token=settings.bot_token)
    chat_id = int(primary_chat["chat_id"])
    thread_id = primary_chat.get("thread_id")
    sent = 0

    for sug in pending:
        rows = [
            [
                InlineKeyboardButton(btn["text"], callback_data=btn["callback_data"])
                for btn in row
            ]
            for row in build_suggestion_keyboard(int(sug["id"]))
        ]
        raw_card = format_suggestion_card_text(sug)
        send_kwargs: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": markdown_to_telegram_html(raw_card),
            "parse_mode": "HTML",
            "reply_markup": InlineKeyboardMarkup(rows),
        }
        if thread_id is not None:
            send_kwargs["message_thread_id"] = int(thread_id)
        try:
            await bot.send_message(**send_kwargs)
        except Exception:
            send_kwargs["text"] = strip_markdown_plain(raw_card)
            send_kwargs.pop("parse_mode", None)
            await bot.send_message(**send_kwargs)
        db.mark_suggestion_notified(int(sug["id"]))
        sent += 1

    print(f"OK: {sent} sugestão(ões) enviada(s) para o chat {chat_id}.")
    return sent


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI para operações com sugestões e contexto dos agentes."""
    parser = argparse.ArgumentParser(description="CLI de sugestões reais do projeto Minha Casa.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("context", help="Imprime contexto atual do SQLite para os agentes pesquisadores.")

    imp = sub.add_parser("import-json", help="Importa sugestões estruturadas de um arquivo JSON.")
    imp.add_argument("json_file", type=Path, help="Caminho do arquivo JSON com as sugestões.")

    ntf = sub.add_parser("notify", help="Envia sugestões pendentes para o chat principal no Telegram.")
    ntf.add_argument("--limit", type=int, default=5, help="Máximo de cards a enviar.")

    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    settings = load_settings()
    db = MinhaCasaDB(settings.db_path)

    if args.command == "context":
        print(json.dumps(db.export_agent_context(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "import-json":
        result = import_suggestions_from_file(db, args.json_file)
        print(
            f"Importação concluída: {result['inserted']} inserida(s), {result['skipped']} duplicada(s)."
        )
        return 0

    if args.command == "notify":
        asyncio.run(notify_pending_suggestions_telegram(limit=args.limit))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
