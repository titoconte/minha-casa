"""Helper centralizado de callbacks inline do Telegram seguindo a Regra Global de Interatividade."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from minha_casa.bot.telegram_format import markdown_to_telegram_html, strip_markdown_plain

logger = logging.getLogger(__name__)


async def _send_formatted_message(
    bot: Any,
    chat_id: int,
    text: str,
    thread_id: Optional[int] = None,
    reply_markup: Any = None,
    parse_mode: Optional[str] = None,
) -> None:
    """Envia mensagem formatada em Telegram HTML a partir de Markdown, com fallback seguro em texto puro."""
    use_html = parse_mode is None or parse_mode == "HTML"
    rendered = markdown_to_telegram_html(text) if use_html else text

    kwargs: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": rendered,
    }
    if thread_id is not None:
        kwargs["message_thread_id"] = thread_id
    if reply_markup is not None:
        kwargs["reply_markup"] = reply_markup
    if use_html:
        kwargs["parse_mode"] = "HTML"
    elif parse_mode:
        kwargs["parse_mode"] = parse_mode

    try:
        await bot.send_message(**kwargs)
    except Exception as exc:
        if not use_html:
            raise
        logger.warning("Fallback para texto puro após erro HTML no Telegram: %s", exc)
        fallback_kwargs: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": strip_markdown_plain(text),
        }
        if thread_id is not None:
            fallback_kwargs["message_thread_id"] = thread_id
        if reply_markup is not None:
            fallback_kwargs["reply_markup"] = reply_markup
        await bot.send_message(**fallback_kwargs)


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

    # 1. Envia nova mensagem explícita confirmando a decisão tomada
    await _send_formatted_message(
        bot=bot,
        chat_id=chat_id,
        text=confirmation_text,
        thread_id=thread_id,
        parse_mode=parse_mode,
    )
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
        await _send_formatted_message(
            bot=bot,
            chat_id=chat_id,
            text=follow_up_text,
            thread_id=thread_id,
            reply_markup=follow_up_markup,
            parse_mode=parse_mode,
        )
        result["follow_up_sent"] = True

    return result
