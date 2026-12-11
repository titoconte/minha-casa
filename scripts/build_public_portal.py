"""Gerador e validador determinístico do portal estático da Vercel (`public/`) a partir de `docs/plans/*.html`."""

from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

# Padrões sensíveis bloqueados para evitar exposição acidental de credenciais ou CPFs na Vercel
SENSITIVE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("authz_token", re.compile(r"authz_token\s*[:=]\s*\S+", re.IGNORECASE)),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)),
    ("cpf_formatado", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
]

TITLE_RE = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
HEADER_P_RE = re.compile(
    r"<header[^>]*>.*?<p[^>]*>(.*?)</p>.*?</header>", re.IGNORECASE | re.DOTALL
)
BADGE_RE = re.compile(
    r'<span\s+class="hero-badge"[^>]*>(.*?)</span>', re.IGNORECASE | re.DOTALL
)
TAG_STRIP_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class PlanMetadata:
    """Metadados extraídos de um arquivo HTML de plano para renderização no índice."""

    filename: str
    title: str
    description: str
    badges: Tuple[str, ...]


def resolve_repo_root() -> Path:
    """Resolve o diretório raiz do repositório a partir da localização deste script."""
    return Path(__file__).resolve().parent.parent


def strip_html_tags(raw_html: str) -> str:
    """Remove tags HTML e normaliza espaços em branco para exibição segura em texto."""
    cleaned = TAG_STRIP_RE.sub("", raw_html)
    unescaped = html.unescape(cleaned)
    return " ".join(unescaped.split()).strip()


def find_sensitive_matches(text: str) -> List[str]:
    """Verifica se um documento HTML contém padrões sensíveis proibidos em publicação web."""
    findings: List[str] = []
    for label, pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            findings.append(label)
    return findings


def extract_plan_metadata(html_path: Path, content: str) -> PlanMetadata:
    """Extrai título, descrição curta e badges de um arquivo HTML de plano."""
    h1_match = H1_RE.search(content)
    title_match = TITLE_RE.search(content)
    if h1_match:
        title = strip_html_tags(h1_match.group(1))
    elif title_match:
        title = strip_html_tags(title_match.group(1))
    else:
        title = html_path.stem.replace("-", " ").title()

    desc_match = HEADER_P_RE.search(content)
    if desc_match:
        description = strip_html_tags(desc_match.group(1))
    else:
        description = "Plano interativo do projeto Minha Casa pronto para consulta no celular."

    badges = tuple(
        strip_html_tags(badge) for badge in BADGE_RE.findall(content)[:4] if strip_html_tags(badge)
    )
    return PlanMetadata(
        filename=html_path.name,
        title=title,
        description=description,
        badges=badges,
    )


def render_index_html(plans: List[PlanMetadata]) -> str:
    """Renderiza a página inicial estática (`public/index.html`) listando todos os planos disponíveis."""
    cards_html: List[str] = []
    for plan in plans:
        safe_title = html.escape(plan.title)
        safe_desc = html.escape(plan.description)
        safe_href = f"planos/{html.escape(plan.filename)}"
        badge_markup = "".join(
            f'<span class="tag">{html.escape(badge)}</span>' for badge in plan.badges
        )
        badges_block = f'<div class="tag-row">{badge_markup}</div>' if badge_markup else ""
        cards_html.append(
            f"""        <a class="plan-card" href="{safe_href}">
          <div class="plan-card-head">
            <h2>{safe_title}</h2>
            <span class="arrow" aria-hidden="true">→</span>
          </div>
          <p>{safe_desc}</p>
          {badges_block}
        </a>"""
        )

    if not cards_html:
        cards_block = (
            '        <div class="empty-state">'
            "Nenhum plano HTML publicado em <code>docs/plans/</code> ainda."
            "</div>"
        )
    else:
        cards_block = "\n".join(cards_html)

    plan_count_label = f"{len(plans)} plano publicado" if len(plans) == 1 else f"{len(plans)} planos publicados"

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="robots" content="noindex, nofollow" />
  <title>Minha Casa — Portal de Planos Interativos</title>
  <style>
    :root {{
      --bg: #f6f4ee;
      --surface: #ffffff;
      --surface-soft: #eef3ee;
      --primary: #1f4b38;
      --primary-light: #2e6b50;
      --accent: #c86d45;
      --text: #1f2924;
      --muted: #5a6b62;
      --border: #dfe5df;
      --shadow: 0 4px 16px rgba(25, 50, 38, 0.08);
      --radius: 16px;
    }}

    * {{
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }}

    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }}

    .hero {{
      background: linear-gradient(135deg, #1a4030 0%, #2b6249 100%);
      color: #fff;
      padding: 28px 18px 24px;
      border-bottom-left-radius: 24px;
      border-bottom-right-radius: 24px;
      box-shadow: 0 6px 20px rgba(26, 64, 48, 0.18);
    }}

    .hero-inner {{
      max-width: 760px;
      margin: 0 auto;
    }}

    .badge-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
    }}

    .hero-badge {{
      display: inline-flex;
      align-items: center;
      font-size: 12px;
      font-weight: 600;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.16);
      border: 1px solid rgba(255, 255, 255, 0.24);
    }}

    .hero h1 {{
      margin: 0 0 8px;
      font-size: 24px;
      line-height: 1.2;
    }}

    .hero p {{
      margin: 0;
      font-size: 14.5px;
      opacity: 0.92;
    }}

    main {{
      max-width: 760px;
      width: 100%;
      margin: 0 auto;
      padding: 20px 16px 32px;
      flex: 1;
    }}

    .section-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 14px;
    }}

    .section-header h2 {{
      margin: 0;
      font-size: 17px;
      color: var(--primary);
    }}

    .count-pill {{
      font-size: 12px;
      font-weight: 600;
      color: var(--primary);
      background: var(--surface-soft);
      padding: 4px 10px;
      border-radius: 999px;
    }}

    .plan-grid {{
      display: grid;
      gap: 14px;
    }}

    .plan-card {{
      display: block;
      text-decoration: none;
      color: inherit;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      box-shadow: var(--shadow);
      transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
    }}

    .plan-card:hover,
    .plan-card:focus-visible {{
      transform: translateY(-2px);
      border-color: var(--primary-light);
      box-shadow: 0 8px 24px rgba(25, 50, 38, 0.13);
      outline: none;
    }}

    .plan-card-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      margin-bottom: 8px;
    }}

    .plan-card h2 {{
      margin: 0;
      font-size: 18px;
      line-height: 1.25;
      color: var(--primary);
    }}

    .arrow {{
      font-size: 18px;
      font-weight: 700;
      color: var(--accent);
      flex-shrink: 0;
    }}

    .plan-card p {{
      margin: 0;
      font-size: 14px;
      color: var(--muted);
    }}

    .tag-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 12px;
    }}

    .tag {{
      font-size: 11.5px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      background: var(--surface-soft);
      color: var(--primary);
    }}

    .empty-state {{
      background: var(--surface);
      border: 1px dashed var(--border);
      border-radius: var(--radius);
      padding: 20px;
      color: var(--muted);
      font-size: 14px;
    }}

    footer {{
      max-width: 760px;
      width: 100%;
      margin: 0 auto;
      padding: 0 16px 24px;
      font-size: 12.5px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-inner">
      <div class="badge-row">
        <span class="hero-badge">🏠 Minha Casa</span>
        <span class="hero-badge">📍 Florianópolis / SC</span>
        <span class="hero-badge">🐾 Pet-Safe (Cães)</span>
      </div>
      <h1>Portal de Planos Interativos</h1>
      <p>Guias práticos de reformas, decoração e jardinagem otimizados para consulta rápida no celular.</p>
    </div>
  </header>

  <main>
    <div class="section-header">
      <h2>Planos disponíveis</h2>
      <span class="count-pill">{html.escape(plan_count_label)}</span>
    </div>
    <div class="plan-grid">
{cards_block}
    </div>
  </main>

  <footer>
    Apenas planos interativos estáticos são publicados neste portal. Fotos reais da casa, banco SQLite e o bot Telegram permanecem exclusivamente locais.
  </footer>
</body>
</html>
"""


def normalize_newlines(text: str) -> str:
    """Normaliza finais de linha CRLF/CR para LF para comparações determinísticas entre Windows e Linux."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def files_differ_normalized(source_text: str, destination: Path) -> bool:
    """Retorna True se o destino não existir ou tiver conteúdo diferente após normalizar finais de linha."""
    if not destination.exists():
        return True
    dest_text = destination.read_text(encoding="utf-8")
    return normalize_newlines(source_text) != normalize_newlines(dest_text)


def build_public_portal(
    plans_dir: Path,
    public_dir: Path,
    check_only: bool = False,
) -> Dict[str, List[str]]:
    """Sincroniza `docs/plans/*.html` para `public/planos/` e gera `public/index.html` (ou valida sincronia em `--check`)."""
    result: Dict[str, List[str]] = {
        "copied": [],
        "in_sync": [],
        "out_of_sync": [],
        "removed": [],
        "blocked_sensitive": [],
    }

    html_files = sorted(plans_dir.glob("*.html")) if plans_dir.exists() else []
    planos_dir = public_dir / "planos"
    valid_plans: List[PlanMetadata] = []
    expected_filenames = set()

    if not check_only:
        planos_dir.mkdir(parents=True, exist_ok=True)

    for source in html_files:
        content = source.read_text(encoding="utf-8")
        sensitive = find_sensitive_matches(content)
        if sensitive:
            result["blocked_sensitive"].append(f"{source.name} ({', '.join(sensitive)})")
            continue

        expected_filenames.add(source.name)
        valid_plans.append(extract_plan_metadata(source, content))
        destination = planos_dir / source.name
        needs_update = files_differ_normalized(content, destination)

        if needs_update:
            if check_only:
                result["out_of_sync"].append(str(destination))
            else:
                shutil.copy2(source, destination)
                result["copied"].append(str(destination))
        else:
            result["in_sync"].append(str(destination))

    # Remove ou sinaliza arquivos HTML antigos em public/planos/ que saíram de docs/plans/
    if planos_dir.exists():
        for existing in sorted(planos_dir.glob("*.html")):
            if existing.name not in expected_filenames:
                if check_only:
                    result["out_of_sync"].append(str(existing))
                else:
                    existing.unlink()
                    result["removed"].append(str(existing))

    # Gera ou valida o index.html da raiz pública
    rendered_index = render_index_html(valid_plans)
    index_path = public_dir / "index.html"
    index_differs = files_differ_normalized(rendered_index, index_path)
    if index_differs:
        if check_only:
            result["out_of_sync"].append(str(index_path))
        else:
            public_dir.mkdir(parents=True, exist_ok=True)
            index_path.write_text(rendered_index, encoding="utf-8", newline="\n")
            result["copied"].append(str(index_path))
    else:
        result["in_sync"].append(str(index_path))

    return result


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Interpreta os argumentos CLI para geração ou checagem do portal estático da Vercel."""
    parser = argparse.ArgumentParser(
        description="Gera ou valida o portal estático public/ para deploy na Vercel."
    )
    parser.add_argument(
        "--plans-dir",
        type=Path,
        default=resolve_repo_root() / "docs" / "plans",
        help="Diretório de origem dos planos HTML.",
    )
    parser.add_argument(
        "--public-dir",
        type=Path,
        default=resolve_repo_root() / "public",
        help="Diretório de saída publicado pela Vercel.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Apenas verifica se public/ está sincronizado sem alterar arquivos.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI do gerador do portal estático da Vercel."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    report = build_public_portal(args.plans_dir, args.public_dir, check_only=args.check)

    if report["blocked_sensitive"]:
        print("ERRO: Padrões sensíveis detectados; publicação em public/ bloqueada:")
        for item in report["blocked_sensitive"]:
            print(f"  - {item}")
        return 2

    if args.check:
        if report["out_of_sync"]:
            print("DESATUALIZADO: Arquivos fora de sincronia em public/:")
            for item in report["out_of_sync"]:
                print(f"  - {item}")
            return 1
        print(f"OK: {len(report['in_sync'])} arquivo(s) em sincronia em {args.public_dir}.")
        return 0

    print(
        f"Portal estático atualizado em {args.public_dir}: "
        f"{len(report['copied'])} gerado(s)/atualizado(s), "
        f"{len(report['in_sync'])} já em dia, "
        f"{len(report['removed'])} removido(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
