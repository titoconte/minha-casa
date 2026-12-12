"""Camada de persistência SQLite (WAL) para o Bot Telegram, problemas e sugestões de materiais reais."""

from __future__ import annotations

import contextlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Set

from minha_casa.core.garden_schedule import validate_pet_safe_garden_input


def utc_now_iso() -> str:
    """Retorna o timestamp UTC atual no formato ISO-8601."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class MinhaCasaDB:
    """Gerencia chats autorizados, conversas, problemas residenciais e fila de sugestões."""

    def __init__(self, db_path: Path) -> None:
        """Inicializa a conexão com o banco SQLite e garante que o schema exista."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Abre uma conexão SQLite WAL em transação e garante o fechamento determinístico ao sair."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            with conn:
                yield conn
        finally:
            conn.close()

    def init_schema(self) -> None:
        """Cria todas as tabelas e índices necessários caso ainda não existam."""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    chat_id INTEGER PRIMARY KEY,
                    thread_id INTEGER,
                    username TEXT,
                    active_environment TEXT NOT NULL DEFAULT 'jardim-quintal-varanda',
                    is_primary INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    environment_id TEXT,
                    message_text TEXT NOT NULL,
                    photo_path TEXT,
                    agent_used TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS problems (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    environment_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    photo_path TEXT,
                    severity TEXT NOT NULL DEFAULT 'media',
                    status TEXT NOT NULL DEFAULT 'open',
                    solution_summary TEXT,
                    materials_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS suggestions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    environment_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL UNIQUE,
                    summary TEXT NOT NULL,
                    materials_json TEXT NOT NULL DEFAULT '[]',
                    estimated_min_brl REAL,
                    estimated_max_brl REAL,
                    pet_safe INTEGER NOT NULL DEFAULT 1,
                    source_report TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    feedback_note TEXT,
                    notified_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS garden_care_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    plant_name TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'done',
                    notes TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS garden_supplies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'low',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS garden_digest_runs (
                    date_slug TEXT PRIMARY KEY,
                    is_monthly INTEGER NOT NULL DEFAULT 0,
                    sent_at TEXT NOT NULL
                );
                """
            )

    def register_chat(
        self,
        chat_id: int,
        username: str = "",
        thread_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Registra ou atualiza um chat no banco, definindo o primeiro chat como principal."""
        now = utc_now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM chats WHERE chat_id = ?", (chat_id,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE chats
                    SET username = ?, thread_id = COALESCE(?, thread_id), updated_at = ?
                    WHERE chat_id = ?
                    """,
                    (username, thread_id, now, chat_id),
                )
            else:
                has_primary = conn.execute(
                    "SELECT 1 FROM chats WHERE is_primary = 1 LIMIT 1"
                ).fetchone()
                is_primary = 0 if has_primary else 1
                conn.execute(
                    """
                    INSERT INTO chats (chat_id, thread_id, username, active_environment, is_primary, created_at, updated_at)
                    VALUES (?, ?, ?, 'jardim-quintal-varanda', ?, ?, ?)
                    """,
                    (chat_id, thread_id, username, is_primary, now, now),
                )
            row = conn.execute(
                "SELECT * FROM chats WHERE chat_id = ?", (chat_id,)
            ).fetchone()
            return dict(row)

    def get_primary_chat(self) -> Optional[Dict[str, Any]]:
        """Retorna o chat principal registrado para envio de notificações agendadas."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chats WHERE is_primary = 1 ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            return dict(row) if row else None

    def is_chat_authorized(self, chat_id: int, allowed_chat_ids: Set[int]) -> bool:
        """Verifica se o chat tem permissão explícita na allowlist ou se é o chat principal registrado."""
        if allowed_chat_ids:
            return chat_id in allowed_chat_ids
        primary = self.get_primary_chat()
        if primary is None:
            return True
        return int(primary["chat_id"]) == int(chat_id)

    def set_active_environment(self, chat_id: int, environment_id: str) -> None:
        """Define o ambiente atualmente em foco para fotos e perguntas rápidas daquele chat."""
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE chats SET active_environment = ?, updated_at = ? WHERE chat_id = ?",
                (environment_id, now, chat_id),
            )

    def get_active_environment(self, chat_id: int) -> str:
        """Retorna o ambiente em foco do chat (padrão: jardim-quintal-varanda)."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT active_environment FROM chats WHERE chat_id = ?", (chat_id,)
            ).fetchone()
            return str(row["active_environment"]) if row else "jardim-quintal-varanda"

    def log_conversation(
        self,
        chat_id: int,
        role: str,
        message_text: str,
        environment_id: Optional[str] = None,
        photo_path: Optional[str] = None,
        agent_used: Optional[str] = None,
    ) -> int:
        """Persiste uma mensagem da conversa (usuário ou agente) para memória contínua."""
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO conversations (chat_id, role, environment_id, message_text, photo_path, agent_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (chat_id, role, environment_id, message_text, photo_path, agent_used, now),
            )
            return int(cur.lastrowid)

    def get_recent_conversations(self, chat_id: int, limit: int = 8) -> List[Dict[str, Any]]:
        """Recupera as últimas mensagens da conversa em ordem cronológica."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM conversations
                WHERE chat_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (chat_id, limit),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    def create_problem(
        self,
        chat_id: int,
        environment_id: str,
        title: str,
        description: str,
        photo_path: Optional[str] = None,
        severity: str = "media",
    ) -> int:
        """Registra um novo problema residencial relatado pelo usuário para pesquisa de soluções."""
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO problems (
                    chat_id, environment_id, title, description, photo_path,
                    severity, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?)
                """,
                (chat_id, environment_id, title, description, photo_path, severity, now, now),
            )
            return int(cur.lastrowid)

    def update_problem_solution(
        self,
        problem_id: int,
        solution_summary: str,
        materials: Optional[List[Dict[str, Any]]] = None,
        status: str = "solving",
    ) -> None:
        """Atualiza um problema com a solução pesquisada e a lista de materiais reais recomendados."""
        now = utc_now_iso()
        materials_json = json.dumps(materials or [], ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE problems
                SET solution_summary = ?, materials_json = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (solution_summary, materials_json, status, now, problem_id),
            )

    def set_problem_status(self, problem_id: int, status: str) -> None:
        """Altera o status de um problema (open, solving, resolved)."""
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE problems SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, problem_id),
            )

    def list_problems(self, status: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Lista problemas registrados, opcionalmente filtrando por status."""
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM problems WHERE status = ? ORDER BY id DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM problems ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            items: List[Dict[str, Any]] = []
            for row in rows:
                item = dict(row)
                item["materials"] = json.loads(item.get("materials_json") or "[]")
                items.append(item)
            return items

    def get_problem(self, problem_id: int) -> Optional[Dict[str, Any]]:
        """Busca um problema específico pelo ID."""
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM problems WHERE id = ?", (problem_id,)).fetchone()
            if not row:
                return None
            item = dict(row)
            item["materials"] = json.loads(item.get("materials_json") or "[]")
            return item

    def add_suggestion(
        self,
        environment_id: str,
        category: str,
        title: str,
        summary: str,
        materials: List[Dict[str, Any]],
        estimated_min_brl: Optional[float] = None,
        estimated_max_brl: Optional[float] = None,
        pet_safe: bool = True,
        source_report: Optional[str] = None,
    ) -> Optional[int]:
        """Insere uma nova sugestão com materiais reais sem duplicar títulos e aplicando a trava pet-safe."""
        validate_pet_safe_garden_input(title, summary, json.dumps(materials, ensure_ascii=False))
        now = utc_now_iso()
        materials_json = json.dumps(materials, ensure_ascii=False)
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO suggestions (
                    environment_id, category, title, summary, materials_json,
                    estimated_min_brl, estimated_max_brl, pet_safe, source_report,
                    status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    environment_id,
                    category,
                    title.strip(),
                    summary.strip(),
                    materials_json,
                    estimated_min_brl,
                    estimated_max_brl,
                    1 if pet_safe else 0,
                    source_report,
                    now,
                    now,
                ),
            )
            if cur.rowcount == 0:
                return None
            return int(cur.lastrowid)

    def list_suggestions(
        self,
        status: Optional[str] = None,
        only_unnotified: bool = False,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Lista sugestões de ambientes/materiais reais aplicando filtros opcionais."""
        clauses: List[str] = []
        params: List[Any] = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        if only_unnotified:
            clauses.append("notified_at IS NULL")
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM suggestions {where_sql} ORDER BY id DESC LIMIT ?",
                params,
            ).fetchall()
            items: List[Dict[str, Any]] = []
            for row in rows:
                item = dict(row)
                item["materials"] = json.loads(item.get("materials_json") or "[]")
                item["pet_safe"] = bool(item["pet_safe"])
                items.append(item)
            return items

    def get_suggestion(self, suggestion_id: int) -> Optional[Dict[str, Any]]:
        """Recupera uma sugestão específica pelo ID."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM suggestions WHERE id = ?", (suggestion_id,)
            ).fetchone()
            if not row:
                return None
            item = dict(row)
            item["materials"] = json.loads(item.get("materials_json") or "[]")
            item["pet_safe"] = bool(item["pet_safe"])
            return item

    def update_suggestion_status(
        self,
        suggestion_id: int,
        status: str,
        feedback_note: Optional[str] = None,
    ) -> None:
        """Atualiza o status de curadoria de uma sugestão (approved, saved, rejected, pending)."""
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE suggestions
                SET status = ?, feedback_note = COALESCE(?, feedback_note), updated_at = ?
                WHERE id = ?
                """,
                (status, feedback_note, now, suggestion_id),
            )

    def mark_suggestion_notified(self, suggestion_id: int) -> None:
        """Marca uma sugestão como já entregue ao usuário no Telegram."""
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE suggestions SET notified_at = ?, updated_at = ? WHERE id = ?",
                (now, now, suggestion_id),
            )

    def log_garden_care(
        self,
        plant_name: str,
        action_type: str,
        status: str = "done",
        notes: str = "",
        chat_id: Optional[int] = None,
    ) -> int:
        """Registra uma ação de cuidado no jardim aplicando a trava pet-safe contra torta de mamona."""
        validate_pet_safe_garden_input(plant_name, action_type, notes)
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO garden_care_logs (chat_id, plant_name, action_type, status, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (chat_id, plant_name.strip(), action_type.strip(), status.strip(), notes.strip(), now),
            )
            return int(cur.lastrowid)

    def list_garden_care_logs(self, limit: int = 15) -> List[Dict[str, Any]]:
        """Lista os registros mais recentes do diário de cuidados do jardim."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM garden_care_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def seed_default_garden_supplies(self) -> None:
        """Popula a lista inicial de insumos pet-safe de jardinagem caso ainda não estejam cadastrados."""
        defaults = [
            ("substrato-carolina", "Substrato leve (Carolina Soil / Biomix)", "Base aerada anti-fungo", "low"),
            ("turfa-sphagnum", "Turfa de Sphagnum (Mirtilo pH 4,5-5,2)", "Manter solo ácido do Mirtilo", "low"),
            ("casca-pinus", "Casca de Pínus moída", "Cobertura e acidez do Mirtilo", "low"),
            ("argila-bidim", "Argila expandida + Manta Bidim", "Drenagem contra chuvas de Floripa", "low"),
            ("humus-minhoca", "Húmus de Minhoca (Pet-Safe)", "Adubação base (zero mamona)", "low"),
            ("bokashi-forth", "Forth Bokashi / Forth Frutas / Forth Flores", "Manutenção pet-safe", "low"),
            ("canela-po", "Canela em pó (cicatrizante de poda)", "Selar cortes grossos", "ok"),
            ("oleo-neem", "Óleo de Neem / Sabão de Potássio", "SOS Planta pet-safe", "low"),
        ]
        now = utc_now_iso()
        with self._connect() as conn:
            for slug, name, note, status in defaults:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO garden_supplies (slug, name, note, status, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (slug, name, note, status, now),
                )

    def list_garden_supplies(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lista os insumos de jardinagem cadastrados, opcionalmente filtrando por status (ok/low)."""
        self.seed_default_garden_supplies()
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM garden_supplies WHERE status = ? ORDER BY id ASC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM garden_supplies ORDER BY id ASC"
                ).fetchall()
            return [dict(r) for r in rows]

    def toggle_garden_supply(self, supply_id: int) -> Optional[Dict[str, Any]]:
        """Alterna o status de um insumo entre 'ok' (tenho em casa) e 'low' (acabando)."""
        now = utc_now_iso()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM garden_supplies WHERE id = ?", (supply_id,)
            ).fetchone()
            if not row:
                return None
            new_status = "ok" if row["status"] == "low" else "low"
            conn.execute(
                "UPDATE garden_supplies SET status = ?, updated_at = ? WHERE id = ?",
                (new_status, now, supply_id),
            )
            updated = conn.execute(
                "SELECT * FROM garden_supplies WHERE id = ?", (supply_id,)
            ).fetchone()
            return dict(updated) if updated else None

    def has_garden_digest_run(self, date_slug: str) -> bool:
        """Verifica se o aviso automático de sábado já foi enviado na data informada (evita spam duplicado)."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM garden_digest_runs WHERE date_slug = ? LIMIT 1",
                (date_slug,),
            ).fetchone()
            return row is not None

    def record_garden_digest_run(self, date_slug: str, is_monthly: bool = False) -> None:
        """Registra o envio concluído do aviso de sábado para garantir idempotência no mesmo dia."""
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO garden_digest_runs (date_slug, is_monthly, sent_at)
                VALUES (?, ?, ?)
                """,
                (date_slug, 1 if is_monthly else 0, now),
            )

    def export_agent_context(self) -> Dict[str, Any]:
        """Consolida problemas abertos e histórico recente de sugestões para orientar os agentes pesquisadores."""
        return {
            "open_problems": self.list_problems(status="open", limit=15),
            "solving_problems": self.list_problems(status="solving", limit=10),
            "approved_suggestions": self.list_suggestions(status="approved", limit=15),
            "rejected_suggestions": self.list_suggestions(status="rejected", limit=15),
            "pending_suggestions_count": len(self.list_suggestions(status="pending", limit=100)),
            "recent_garden_care": self.list_garden_care_logs(limit=10),
            "low_garden_supplies": [s["name"] for s in self.list_garden_supplies(status="low")],
        }
