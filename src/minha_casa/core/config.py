"""Carregamento seguro de configurações do Bot Minha Casa a partir de variáveis de ambiente."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Set

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Estrutura imutável de configuração em tempo de execução do projeto Minha Casa."""

    repo_root: Path
    bot_token: str
    bot_username: str
    allowed_chat_ids: Set[int]
    db_path: Path
    obsidian_vault: Path
    agy_path: Path
    agy_timeout: str
    agy_effort: str
    health_port: int = 3812


def resolve_repo_root() -> Path:
    """Resolve o diretório raiz do repositório a partir de src/minha_casa/core/config.py."""
    return Path(__file__).resolve().parents[3]


def parse_chat_id_list(raw_value: str) -> Set[int]:
    """Converte uma lista separada por vírgulas em conjunto de chat_ids inteiros válidos."""
    result: Set[int] = set()
    for chunk in (raw_value or "").split(","):
        cleaned = chunk.strip()
        if not cleaned:
            continue
        try:
            result.add(int(cleaned))
        except ValueError:
            continue
    return result


def load_settings(env_file: Path | None = None) -> Settings:
    """Carrega variáveis do arquivo .env local e retorna o objeto Settings preenchido."""
    repo_root = resolve_repo_root()
    target_env = env_file if env_file is not None else (repo_root / ".env")
    if target_env.exists():
        load_dotenv(dotenv_path=target_env, override=False)

    raw_db = os.getenv("MINHA_CASA_DB_PATH", "data/minha_casa.db")
    db_path = Path(raw_db)
    if not db_path.is_absolute():
        db_path = repo_root / db_path

    obsidian_vault = Path(
        os.getenv(
            "MINHA_CASA_OBSIDIAN_VAULT",
            r"C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa",
        )
    )
    agy_path = Path(
        os.getenv(
            "MINHA_CASA_AGY_PATH",
            r"C:\Users\titoc\AppData\Local\agy\bin\agy.exe",
        )
    )

    return Settings(
        repo_root=repo_root,
        bot_token=os.getenv("MINHA_CASA_BOT_TOKEN", "").strip(),
        bot_username=os.getenv("MINHA_CASA_BOT_USERNAME", "minha_casa_bot").strip(),
        allowed_chat_ids=parse_chat_id_list(os.getenv("MINHA_CASA_ALLOWED_CHAT_IDS", "")),
        db_path=db_path,
        obsidian_vault=obsidian_vault,
        agy_path=agy_path,
        agy_timeout=os.getenv("MINHA_CASA_AGY_TIMEOUT", "10m").strip() or "10m",
        agy_effort=os.getenv("MINHA_CASA_AGY_EFFORT", "medium").strip() or "medium",
        health_port=int(os.getenv("MINHA_CASA_HEALTH_PORT", "3812").strip() or "3812"),
    )
