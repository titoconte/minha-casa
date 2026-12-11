"""Sincronizador determinístico de documentação entre o workspace Minha Casa e o vault Obsidian."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

DEFAULT_OBSIDIAN_VAULT = Path(r"C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa")

# Mapeamento explícito entre subpastas do repositório e pastas organizadas no vault Obsidian
FOLDER_MAPPING: Dict[str, str] = {
    "pesquisas": "02-Pesquisas",
    "auditorias": "03-Auditorias-UX-UI",
    "plans": "04-Planos-PO",
    "ambientes": "06-Ambientes",
}

# Padrões simples para impedir vazamento acidental de credenciais ou CPFs nas notas Markdown
SENSITIVE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("authz_token", re.compile(r"authz_token\s*[:=]\s*\S+", re.IGNORECASE)),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)),
    ("cpf_formatado", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
]


def resolve_repo_root() -> Path:
    """Resolve o diretório raiz do repositório a partir da localização deste script."""
    return Path(__file__).resolve().parent.parent


def find_sensitive_matches(text: str) -> List[str]:
    """Verifica se um texto Markdown contém padrões sensíveis proibidos no Obsidian."""
    findings: List[str] = []
    for label, pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            findings.append(label)
    return findings


def build_sync_plan(docs_dir: Path, vault_dir: Path) -> List[Tuple[Path, Path]]:
    """Monta a lista de pares (origem no repositório, destino no vault Obsidian) para arquivos Markdown."""
    plan: List[Tuple[Path, Path]] = []
    if not docs_dir.exists():
        return plan

    for md_file in sorted(docs_dir.rglob("*.md")):
        rel_path = md_file.relative_to(docs_dir)
        parts = rel_path.parts
        if len(parts) == 1:
            target = vault_dir / parts[0]
        else:
            mapped_top = FOLDER_MAPPING.get(parts[0], parts[0])
            target = vault_dir / mapped_top / Path(*parts[1:])
        plan.append((md_file, target))
    return plan


def files_differ(source: Path, destination: Path) -> bool:
    """Retorna True se o arquivo de destino não existir ou possuir conteúdo diferente da origem (ignorando CRLF/LF)."""
    if not destination.exists():
        return True
    src_text = source.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    dst_text = destination.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return src_text != dst_text


def sync_docs_to_obsidian(
    docs_dir: Path,
    vault_dir: Path,
    check_only: bool = False,
) -> Dict[str, List[str]]:
    """Espelha documentos Markdown de docs/ para o vault Obsidian ou apenas audita divergências."""
    plan = build_sync_plan(docs_dir, vault_dir)
    result: Dict[str, List[str]] = {
        "copied": [],
        "in_sync": [],
        "out_of_sync": [],
        "blocked_sensitive": [],
    }

    if not check_only:
        vault_dir.mkdir(parents=True, exist_ok=True)
        for mapped_folder in FOLDER_MAPPING.values():
            (vault_dir / mapped_folder).mkdir(parents=True, exist_ok=True)

    for source, destination in plan:
        content = source.read_text(encoding="utf-8")
        sensitive = find_sensitive_matches(content)
        if sensitive:
            result["blocked_sensitive"].append(f"{source.name} ({', '.join(sensitive)})")
            continue

        if files_differ(source, destination):
            if check_only:
                result["out_of_sync"].append(str(destination))
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                result["copied"].append(str(destination))
        else:
            result["in_sync"].append(str(destination))

    return result


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Interpreta os argumentos de linha de comando para execução manual ou em modo --check."""
    parser = argparse.ArgumentParser(
        description="Espelha docs/ do projeto Minha Casa para o vault Obsidian."
    )
    parser.add_argument(
        "--docs-dir",
        type=Path,
        default=resolve_repo_root() / "docs",
        help="Diretório de origem dos documentos Markdown no repositório.",
    )
    parser.add_argument(
        "--vault-dir",
        type=Path,
        default=DEFAULT_OBSIDIAN_VAULT,
        help="Diretório de destino do vault Obsidian Minha-Casa.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Apenas valida se todos os arquivos já estão espelhados sem gravar nada.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI do sincronizador de documentação para o Obsidian."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    report = sync_docs_to_obsidian(args.docs_dir, args.vault_dir, check_only=args.check)

    if report["blocked_sensitive"]:
        print("ERRO: Padrões sensíveis detectados; espelhamento bloqueado:")
        for item in report["blocked_sensitive"]:
            print(f"  - {item}")
        return 2

    if args.check:
        if report["out_of_sync"]:
            print("DESATUALIZADO: Arquivos fora de sincronia com o Obsidian:")
            for item in report["out_of_sync"]:
                print(f"  - {item}")
            return 1
        print(f"OK: {len(report['in_sync'])} documento(s) sincronizado(s) com {args.vault_dir}.")
        return 0

    print(
        f"Sincronização concluída em {args.vault_dir}: "
        f"{len(report['copied'])} atualizado(s), {len(report['in_sync'])} já em dia."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
