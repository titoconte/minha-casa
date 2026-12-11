"""Conversor seguro de Markdown (GFM) para HTML compatível com a Bot API do Telegram."""

from __future__ import annotations

import html
import re
from typing import List, Tuple

MAX_TELEGRAM_RAW_CHUNK = 3400


def _convert_markdown_tables(text: str) -> str:
    """Converte tabelas Markdown em linhas estruturadas legíveis em telas de celular."""
    lines = text.splitlines()
    output: List[str] = []
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        if (
            "|" in line
            and idx + 1 < len(lines)
            and re.match(r"^\s*\|?[\s:\-|\t]+\|?\s*$", lines[idx + 1])
            and "-" in lines[idx + 1]
        ):
            headers = [c.strip() for c in line.strip().strip("|").split("|")]
            idx += 2
            while idx < len(lines) and "|" in lines[idx] and lines[idx].strip():
                cells = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
                pairs: List[str] = []
                for col_idx, cell in enumerate(cells):
                    if not cell:
                        continue
                    header = headers[col_idx] if col_idx < len(headers) else ""
                    if header:
                        pairs.append(f"**{header}:** {cell}")
                    else:
                        pairs.append(cell)
                if pairs:
                    output.append("- " + " · ".join(pairs))
                idx += 1
            continue

        output.append(line)
        idx += 1

    return "\n".join(output)


def _extract_placeholders(
    text: str,
) -> Tuple[str, List[Tuple[str, str]]]:
    """Protege blocos de código e trechos inline antes do escape HTML e formatação."""
    placeholders: List[Tuple[str, str]] = []

    def _store(rendered_html: str) -> str:
        token = f"\x00TGPH{len(placeholders)}\x00"
        placeholders.append((token, rendered_html))
        return token

    # 1. Blocos de código com crases triplas ```lang ... ```
    def _replace_fenced(match: re.Match[str]) -> str:
        code_body = match.group(2).strip("\n")
        return _store(f"<pre><code>{html.escape(code_body)}</code></pre>")

    protected = re.sub(
        r"```([a-zA-Z0-9_+-]*)\n?(.*?)```",
        _replace_fenced,
        text,
        flags=re.DOTALL,
    )

    # 2. Código inline `codigo`
    def _replace_inline_code(match: re.Match[str]) -> str:
        return _store(f"<code>{html.escape(match.group(1))}</code>")

    protected = re.sub(r"`([^`\n]+)`", _replace_inline_code, protected)

    # 3. Links Markdown [texto](https://url)
    def _replace_link(match: re.Match[str]) -> str:
        label = html.escape(match.group(1).strip())
        url = html.escape(match.group(2).strip(), quote=True)
        return _store(f'<a href="{url}">{label}</a>')

    protected = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        _replace_link,
        protected,
    )

    return protected, placeholders


def markdown_to_telegram_html(text: str) -> str:
    """Converte texto Markdown (incluindo saídas de IA) em HTML válido para o Telegram."""
    normalized = (text or "").replace("\r\n", "\n").strip()
    if not normalized:
        return "(sem resposta)"

    normalized = _convert_markdown_tables(normalized)
    protected, placeholders = _extract_placeholders(normalized)

    # Escapa caracteres HTML literais do texto comum (<, >, &)
    escaped = html.escape(protected, quote=False)

    # Processamento linha a linha (títulos, listas, citações e divisórias)
    formatted_lines: List[str] = []
    quote_buffer: List[str] = []

    def _flush_quotes() -> None:
        if quote_buffer:
            formatted_lines.append("<blockquote>" + "\n".join(quote_buffer) + "</blockquote>")
            quote_buffer.clear()

    for raw_line in escaped.split("\n"):
        stripped = raw_line.strip()

        # Citação (> texto) — note que '>' já foi escapado para '&gt;'
        quote_match = re.match(r"^\s*&gt;\s?(.*)$", raw_line)
        if quote_match:
            quote_buffer.append(quote_match.group(1))
            continue
        _flush_quotes()

        # Linha divisória (--- ou ***)
        if re.match(r"^(\-{3,}|\*{3,}|_{3,})$", stripped):
            formatted_lines.append("──────────")
            continue

        # Títulos (#, ##, ###, ####)
        heading_match = re.match(r"^\s*#{1,6}\s+(.+)$", raw_line)
        if heading_match:
            title_clean = re.sub(r"\*\*(.+?)\*\*", r"\1", heading_match.group(1).strip())
            formatted_lines.append(f"\n<b>{title_clean}</b>")
            continue

        # Listas com hífen ou asterisco no início da linha
        bullet_match = re.match(r"^(\s*)[-*]\s+(.+)$", raw_line)
        if bullet_match:
            indent = "  " if len(bullet_match.group(1)) >= 2 else ""
            formatted_lines.append(f"{indent}• {bullet_match.group(2)}")
            continue

        formatted_lines.append(raw_line)

    _flush_quotes()
    rendered = "\n".join(formatted_lines)

    # Formatações inline: negrito (**x** / __x__), tachado (~~x~~) e itálico (*x*)
    rendered = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", rendered, flags=re.DOTALL)
    rendered = re.sub(r"__(.+?)__", r"<b>\1</b>", rendered, flags=re.DOTALL)
    rendered = re.sub(r"~~(.+?)~~", r"<s>\1</s>", rendered, flags=re.DOTALL)
    rendered = re.sub(
        r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])",
        r"<i>\1</i>",
        rendered,
    )

    # Restaura blocos de código, inline code e links sem risco de dupla formatação
    for token, html_value in placeholders:
        rendered = rendered.replace(token, html_value)

    # Compacta múltiplas linhas vazias consecutivas
    rendered = re.sub(r"\n{3,}", "\n\n", rendered).strip()
    return rendered


def strip_markdown_plain(text: str) -> str:
    """Remove marcações Markdown básicas para uso como fallback em texto puro."""
    plain = (text or "").replace("\r\n", "\n")
    plain = re.sub(r"```[a-zA-Z0-9_+-]*\n?", "", plain)
    plain = plain.replace("```", "")
    plain = re.sub(r"\*\*(.+?)\*\*", r"\1", plain)
    plain = re.sub(r"__(.+?)__", r"\1", plain)
    plain = re.sub(r"`([^`\n]+)`", r"\1", plain)
    plain = re.sub(r"^\s*#{1,6}\s+", "", plain, flags=re.MULTILINE)
    return plain.strip() or "(sem resposta)"


def split_and_format_telegram_html(
    text: str,
    max_raw_chunk: int = MAX_TELEGRAM_RAW_CHUNK,
) -> List[Tuple[str, str]]:
    """Divide Markdown longo em blocos seguros e retorna pares (html_formatado, fallback_texto_puro)."""
    clean = (text or "").replace("\r\n", "\n").strip()
    if not clean:
        return [("(sem resposta)", "(sem resposta)")]

    raw_chunks: List[str] = []
    remaining = clean
    while len(remaining) > max_raw_chunk:
        cut = remaining.rfind("\n\n", 0, max_raw_chunk)
        if cut < max_raw_chunk // 3:
            cut = remaining.rfind("\n", 0, max_raw_chunk)
        if cut < max_raw_chunk // 3:
            cut = max_raw_chunk
        piece = remaining[:cut].strip()
        if piece:
            raw_chunks.append(piece)
        remaining = remaining[cut:].strip()
    if remaining:
        raw_chunks.append(remaining)

    return [
        (markdown_to_telegram_html(chunk), strip_markdown_plain(chunk))
        for chunk in raw_chunks
    ]
