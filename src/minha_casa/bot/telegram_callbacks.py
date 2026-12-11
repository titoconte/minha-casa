"""Helper centralizado de callbacks inline do Telegram seguindo a Regra Global de Interatividade."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


async def confirm_and_delete_callback_message(
    query: Any,
    confirmation_text: str,
    follow_up_text: Optional[str] = None,
    follow_up_markup: Any = None,
    parse_mode: Optional[str] = None,
) -> Dict[str, bool]:
    """Confirma decisão em nova mensagem (preservando thread), apaga card original e envia próximo passo."""
    result = {
        "confirmed": False,
        "deleted": False,
        "fallback_markup_cleared": False,
        "follow_up_sent": False,
    }

    try:
        await query.answer()
    except Exception as exc:  # pragma: no cover - rede/telegram defensivo
        logger.warning("Falha ao responder CallbackQuery: %s", exc)

    message = getattr(query, "message", None)
    if message is None:
        return result

    chat_id = message.chat_id
    thread_id = getattr(message, "message_thread_id", None)
    bot = query.get_bot() if hasattr(query, "get_bot") else message.get_bot()

    confirm_kwargs: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": confirmation_text,
    }
    if thread_id is not None:
        confirm_kwargs["message_thread_id"] = thread_id
    if parse_mode:
        confirm_kwargs["parse_mode"] = parse_mode

    # 1. Envia nova mensagem explícita confirmando a decisão tomada
    await bot.send_message(**confirm_kwargs)
    result["confirmed"] = True

    # 2. Apaga a mensagem original com os botões clicados (fallback apenas se Telegram recusar >48h)
    try:
        await message.delete()
        result["deleted"] = True
    except Exception as exc:
        logger.info("Deleção recusada pelo Telegram (%s); removendo reply_markup como fallback.", exc)
        try:
            await query.edit_message_reply_markup(reply_markup=None)
            result["fallback_markup_cleared"] = True
        except Exception as fallback_exc:  # pragma: no cover - defensivo
            logger.warning("Falha também no fallback de remoção de reply_markup: %s", fallback_exc)

    # 3. Se houver submenu ou próximo passo, envia novo card limpo ao final do chat
    if follow_up_text:
        follow_kwargs: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": follow_up_text,
        }
        if thread_id is not None:
            follow_kwargs["message_thread_id"] = thread_id
        if follow_up_markup is not None:
            follow_kwargs["reply_markup"] = follow_up_markup
        if parse_mode:
            follow_kwargs["parse_mode"] = parse_mode

        await bot.send_message(**follow_kwargs)
        result["follow_up_sent"] = True

    return result
