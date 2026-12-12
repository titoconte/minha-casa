"""Bot dedicado do Telegram para o projeto Minha Casa (Reformas, Decoração, Jardinagem & Soluções Reais)."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from minha_casa.bot.health_server import BotHealthServer
from minha_casa.bot.telegram_callbacks import confirm_and_delete_callback_message
from minha_casa.bot.telegram_format import (
    markdown_to_telegram_html,
    split_and_format_telegram_html,
    strip_markdown_plain,
)
from minha_casa.core.agent_bridge import (
    SPECIALIST_DESCRIPTIONS,
    route_specialist_for_message,
    run_agent_async,
)
from minha_casa.core.cli_suggestions import (
    build_suggestion_keyboard,
    format_suggestion_card_text,
)
from minha_casa.core.config import Settings, load_settings
from minha_casa.core.db import MinhaCasaDB
from minha_casa.core.garden_schedule import (
    PetSafeViolationError,
    build_saturday_digest_keyboard,
    build_saturday_garden_digest,
    fetch_floripa_weather,
    format_12_month_calendar_summary,
)

def configure_bot_logging(log_file: Path) -> None:
    """Configura logging UTF-8 em arquivo local e stdout evitando falso erro no PowerShell 5.1."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )
    # Evita que URLs com o token do Telegram apareçam nos logs locais do httpx
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


logger = logging.getLogger("minha_casa.bot")

MAX_TELEGRAM_CHUNK = 3900

DEFAULT_ENVIRONMENTS: List[Dict[str, str]] = [
    {"id": "jardim-quintal-varanda", "nome": "🌿 Jardim / Quintal / Varanda (Sprint 01)"},
    {"id": "sala", "nome": "🛋️ Sala de Estar / Jantar"},
    {"id": "cozinha", "nome": "🍳 Cozinha / Área de Serviço"},
    {"id": "banheiro", "nome": "🚿 Banheiro(s)"},
    {"id": "quarto", "nome": "🛏️ Quarto / Home Office"},
    {"id": "externo-geral", "nome": "🏠 Fachada / Muros / Telhado"},
]


def split_telegram_message(text: str, limit: int = MAX_TELEGRAM_CHUNK) -> List[str]:
    """Divide textos longos em blocos seguros abaixo do limite de 4096 caracteres do Telegram."""
    clean = (text or "").strip()
    if not clean:
        return ["(sem resposta)"]
    if len(clean) <= limit:
        return [clean]

    chunks: List[str] = []
    remaining = clean
    while len(remaining) > limit:
        cut = remaining.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks


def sanitize_slug(value: str) -> str:
    """Converte um texto livre em identificador seguro para nomes de pasta/arquivo."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (value or "geral").strip().lower()).strip("-")
    return cleaned[:48] or "geral"


def load_environments_list(repo_root: Path) -> List[Dict[str, str]]:
    """Carrega ambientes definidos em data/casa_estado.json complementados pelos padrões da casa."""
    env_map: Dict[str, Dict[str, str]] = {e["id"]: e for e in DEFAULT_ENVIRONMENTS}
    state_file = repo_root / "data" / "casa_estado.json"
    if state_file.exists():
        try:
            data = json.loads(state_file.read_text(encoding="utf-8"))
            for item in data.get("ambientes", []):
                env_id = str(item.get("id", "")).strip()
                if env_id:
                    env_map[env_id] = {"id": env_id, "nome": str(item.get("nome", env_id))}
        except (OSError, json.JSONDecodeError):
            pass
    return list(env_map.values())


def build_main_menu_markup() -> InlineKeyboardMarkup:
    """Monta o teclado inline principal do Bot Minha Casa."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🌿 Jardim & Poda", callback_data="menu:garden"),
                InlineKeyboardButton("🧪 Insumos", callback_data="menu:supplies"),
            ],
            [
                InlineKeyboardButton("🔧 Reportar Problema", callback_data="menu:problem_help"),
                InlineKeyboardButton("💡 Ver Sugestões Reais", callback_data="menu:suggestions"),
            ],
            [
                InlineKeyboardButton("🏠 Trocar Ambiente Ativo", callback_data="menu:environments"),
                InlineKeyboardButton("🔍 Pesquisar Materiais", callback_data="menu:research_now"),
            ],
            [
                InlineKeyboardButton("📋 Problemas Abertos", callback_data="menu:problems_list"),
                InlineKeyboardButton("📊 Status do Projeto", callback_data="menu:status"),
            ],
        ]
    )


def build_supplies_markup(supplies: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Constrói teclado inline para alternar rapidamente insumos entre Tenho e Acabando."""
    rows: List[List[InlineKeyboardButton]] = []
    for item in supplies:
        prefix = "✅" if item["status"] == "ok" else "🛒"
        rows.append(
            [
                InlineKeyboardButton(
                    f"{prefix} {item['name']}",
                    callback_data=f"supply:toggle:{item['id']}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton("🌿 Resumo Jardim", callback_data="menu:garden"),
            InlineKeyboardButton("🏠 Menu Principal", callback_data="menu:home"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def build_environments_markup(repo_root: Path) -> InlineKeyboardMarkup:
    """Constrói teclado inline com os ambientes disponíveis para selecionar foco."""
    envs = load_environments_list(repo_root)
    rows = [
        [InlineKeyboardButton(env["nome"], callback_data=f"env:set:{env['id']}")]
        for env in envs
    ]
    rows.append([InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="menu:home")])
    return InlineKeyboardMarkup(rows)


def build_photo_action_markup(problem_id: int) -> InlineKeyboardMarkup:
    """Monta teclado de escolha de especialista para analisar uma foto enviada pelo usuário."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🔧 Resolver Problema / Reforma",
                    callback_data=f"photo:solucionador-problemas-casa:{problem_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "🌿 Paisagismo Pet-Safe Floripa",
                    callback_data=f"photo:paisagista-jardim-floripa:{problem_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "🎨 Decoração + Materiais Reais",
                    callback_data=f"photo:curador-decoracao-espacial:{problem_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    "💰 Pesquisar Materiais e Preços",
                    callback_data=f"photo:pesquisador-precos-fornecedores:{problem_id}",
                )
            ],
        ]
    )


class MinhaCasaBotApp:
    """Orquestra handlers do Telegram, persistência SQLite e chamadas aos agentes pesquisadores."""

    def __init__(self, settings: Settings, db: MinhaCasaDB) -> None:
        """Armazena dependências de configuração e banco de dados do bot."""
        self.settings = settings
        self.db = db
        self._background_tasks: set[asyncio.Task[Any]] = set()

    def _spawn_background(self, coro: Any) -> None:
        """Agenda uma tarefa assíncrona mantendo referência forte até a conclusão."""
        task = asyncio.create_task(coro)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def _guard_chat(self, update: Update) -> Optional[int]:
        """Valida autorização do chat e registra o chat principal automaticamente no primeiro contato."""
        chat = update.effective_chat
        if chat is None:
            return None
        chat_id = int(chat.id)
        if not self.db.is_chat_authorized(chat_id, self.settings.allowed_chat_ids):
            if update.effective_message:
                await update.effective_message.reply_text(
                    "🔒 Este bot é privado do projeto Minha Casa."
                )
            return None

        user = update.effective_user
        username = (user.username or user.first_name or "") if user else ""
        thread_id = getattr(update.effective_message, "message_thread_id", None)
        self.db.register_chat(chat_id=chat_id, username=username, thread_id=thread_id)
        return chat_id

    async def _send_text(
        self,
        bot: Any,
        chat_id: int,
        text: str,
        thread_id: Optional[int] = None,
        reply_markup: Any = None,
    ) -> None:
        """Converte Markdown para Telegram HTML e envia em blocos seguros com fallback para texto puro."""
        formatted_chunks = split_and_format_telegram_html(text)
        for idx, (html_chunk, plain_chunk) in enumerate(formatted_chunks):
            is_last = idx == len(formatted_chunks) - 1
            kwargs: Dict[str, Any] = {
                "chat_id": chat_id,
                "text": html_chunk,
                "parse_mode": "HTML",
            }
            if thread_id is not None:
                kwargs["message_thread_id"] = thread_id
            if reply_markup is not None and is_last:
                kwargs["reply_markup"] = reply_markup
            try:
                await bot.send_message(**kwargs)
            except Exception as exc:
                logger.warning("Fallback para texto puro no envio ao Telegram: %s", exc)
                fallback_kwargs: Dict[str, Any] = {
                    "chat_id": chat_id,
                    "text": plain_chunk,
                }
                if thread_id is not None:
                    fallback_kwargs["message_thread_id"] = thread_id
                if reply_markup is not None and is_last:
                    fallback_kwargs["reply_markup"] = reply_markup
                await bot.send_message(**fallback_kwargs)

    async def _reply_formatted(
        self,
        message: Any,
        text: str,
        reply_markup: Any = None,
    ) -> None:
        """Responde diretamente a uma mensagem convertendo Markdown para Telegram HTML com fallback."""
        html_text = markdown_to_telegram_html(text)
        try:
            await message.reply_text(
                html_text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        except Exception as exc:
            logger.warning("Fallback para texto puro em reply_text: %s", exc)
            await message.reply_text(
                strip_markdown_plain(text),
                reply_markup=reply_markup,
            )

    async def _send_typing_once(
        self,
        bot: Any,
        chat_id: int,
        thread_id: Optional[int],
    ) -> None:
        """Envia uma ação nativa 'digitando...' ao chat do Telegram preservando o tópico."""
        try:
            kwargs: Dict[str, Any] = {
                "chat_id": chat_id,
                "action": ChatAction.TYPING,
            }
            if thread_id is not None:
                kwargs["message_thread_id"] = thread_id
            await bot.send_chat_action(**kwargs)
        except Exception:
            pass

    async def _keep_typing_indicator(
        self,
        bot: Any,
        chat_id: int,
        thread_id: Optional[int],
        stop_event: asyncio.Event,
    ) -> None:
        """Renova o indicador nativo 'digitando...' periodicamente enquanto a pesquisa roda."""
        while not stop_event.is_set():
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=4.5)
                break
            except asyncio.TimeoutError:
                await self._send_typing_once(bot, chat_id, thread_id)

    async def _dispatch_research_task(
        self,
        bot: Any,
        chat_id: int,
        thread_id: Optional[int],
        agent_name: str,
        user_message: str,
        environment_id: str,
        photo_path: Optional[Path] = None,
        problem_id: Optional[int] = None,
        conversational: bool = True,
    ) -> None:
        """Executa o pesquisador em background com indicador 'digitando...' e responde de forma natural."""
        await self._send_typing_once(bot, chat_id, thread_id)
        stop_typing = asyncio.Event()
        typing_task = asyncio.create_task(
            self._keep_typing_indicator(bot, chat_id, thread_id, stop_typing)
        )
        try:
            history = self.db.get_recent_conversations(chat_id, limit=10)
            response = await run_agent_async(
                settings=self.settings,
                agent_name=agent_name,
                user_message=user_message,
                environment_id=environment_id,
                photo_path=photo_path,
                recent_history=history,
                conversational=conversational,
            )
        finally:
            stop_typing.set()
            try:
                await typing_task
            except Exception:
                pass

        self.db.log_conversation(
            chat_id=chat_id,
            role="assistant",
            message_text=response,
            environment_id=environment_id,
            agent_used=agent_name,
        )

        follow_markup = None
        if problem_id is not None:
            self.db.update_problem_solution(
                problem_id=problem_id,
                solution_summary=response[:2000],
                status="solving",
            )
            follow_markup = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "✅ Marcar Problema Resolvido",
                            callback_data=f"prob:resolve:{problem_id}",
                        ),
                        InlineKeyboardButton(
                            "💰 Cotar Materiais",
                            callback_data=f"prob:quote:{problem_id}",
                        ),
                    ],
                    [InlineKeyboardButton("🏠 Menu Principal", callback_data="menu:home")],
                ]
            )

        await self._send_text(
            bot,
            chat_id,
            response,
            thread_id=thread_id,
            reply_markup=follow_markup,
        )

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handler do comando /start e /menu: apresenta status resumido e menu interativo."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return

        env = self.db.get_active_environment(chat_id)
        text = (
            "🏡 Bem-vindo ao Bot **Minha Casa**!\n"
            f"📍 **Ambiente em foco:** `{env}`\n"
            "🐾 **Regra ativa:** 100% Pet-Safe (Cães) · Clima Florianópolis/SC\n\n"
            "Você pode:\n"
            "- Mandar **qualquer mensagem ou foto** de um cômodo, planta ou problema;\n"
            "- Usar `/jardim` para ver o resumo de sazonalidade, clima de Floripa e janelas de poda;\n"
            "- Usar `/calendario` para consultar o calendário dos 12 meses calibrado para Floripa;\n"
            "- Usar `/sos <sintoma>` (ou mandar foto) para diagnóstico **SOS Planta 100% pet-safe**;\n"
            "- Usar `/insumos` para controlar substrato, turfa, húmus e bokashi em casa;\n"
            "- Usar `/problema <descrição>` ou `/pesquisar <tema>` para soluções com materiais reais."
        )
        await self._reply_formatted(
            update.effective_message, text, reply_markup=build_main_menu_markup()
        )

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Exibe resumo de problemas abertos, sugestões pendentes/aprovadas e ambiente ativo."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        await self._reply_formatted(
            update.effective_message,
            self._build_status_text(chat_id),
            reply_markup=build_main_menu_markup(),
        )

    def _build_status_text(self, chat_id: int) -> str:
        """Gera texto resumido com o panorama atual do banco de dados do projeto."""
        env = self.db.get_active_environment(chat_id)
        open_probs = len(self.db.list_problems(status="open"))
        solving_probs = len(self.db.list_problems(status="solving"))
        pending_sugs = len(self.db.list_suggestions(status="pending"))
        approved_sugs = len(self.db.list_suggestions(status="approved"))
        return (
            "📊 **Status — Minha Casa**\n"
            f"- **Ambiente ativo:** `{env}`\n"
            f"- **Problemas:** {open_probs} aberto(s) | {solving_probs} em resolução\n"
            f"- **Sugestões reais:** {pending_sugs} pendente(s) | {approved_sugs} aprovada(s)\n"
            "- **Trava Pet-Safe (Cães):** ATIVA\n"
            "- **Agendamentos:** Sáb `10:00` (Avisos Jardim) · Seg/Sex `11:00` (Materiais Reais) · Qua `13:00` (Radar) · Qua `13:35` (UX/UI)"
        )

    def _build_garden_digest_payload(self) -> tuple[str, InlineKeyboardMarkup]:
        """Monta o texto e os botões inline do resumo atual do jardim calibrado para Floripa."""
        weather = fetch_floripa_weather()
        low_supplies = [s["name"] for s in self.db.list_garden_supplies(status="low")]
        recent_logs = self.db.list_garden_care_logs(limit=5)
        now = datetime.now()
        text = build_saturday_garden_digest(
            reference_date=now,
            weather=weather,
            low_supplies=low_supplies,
            recent_care_logs=recent_logs,
        )
        rows = [
            [
                InlineKeyboardButton(btn["text"], callback_data=btn["callback_data"])
                for btn in row
            ]
            for row in build_saturday_digest_keyboard(now.strftime("%Y%m%d"))
        ]
        return text, InlineKeyboardMarkup(rows)

    def _build_supplies_payload(self) -> tuple[str, InlineKeyboardMarkup]:
        """Monta o resumo de insumos de jardinagem e o teclado de alternância de estoque."""
        supplies = self.db.list_garden_supplies()
        low_count = sum(1 for s in supplies if s["status"] != "ok")
        text = (
            f"🧪 **Insumos de Jardinagem em Casa (Pet-Safe)**\n"
            f"- **Acabando / Comprar:** {low_count} item(ns) · **Em estoque:** {len(supplies) - low_count}\n\n"
            "Toque em qualquer item abaixo para alternar entre **🛒 Acabando** e **✅ Tenho**:"
        )
        return text, build_supplies_markup(supplies)

    async def cmd_jardim(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Exibe o resumo de clima de Floripa, sazonalidade, janelas de poda e botões rápidos."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        text, markup = self._build_garden_digest_payload()
        await self._reply_formatted(update.effective_message, text, reply_markup=markup)

    async def cmd_calendario(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Exibe o calendário resumido dos 12 meses de jardinagem calibrado para Florianópolis."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        text = format_12_month_calendar_summary(datetime.now().month)
        await self._reply_formatted(
            update.effective_message,
            text,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("🌿 Check do Jardim", callback_data="menu:garden"),
                        InlineKeyboardButton("🏠 Menu Principal", callback_data="menu:home"),
                    ]
                ]
            ),
        )

    async def cmd_insumos(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Exibe a lista interativa de insumos pet-safe em casa."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        text, markup = self._build_supplies_payload()
        await self._reply_formatted(update.effective_message, text, reply_markup=markup)

    async def cmd_sos(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Ativa o diagnóstico SOS Planta 100% pet-safe por texto ou orienta envio de foto."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        symptom = " ".join(context.args or []).strip()
        if not symptom:
            await self._reply_formatted(
                update.effective_message,
                "📸 **SOS Planta (100% Pet-Safe)**\n"
                "Me mande agora uma **foto da folha/galho** (com legenda se quiser) ou use:\n"
                "`/sos folhas do mirtilo ficando amareladas`\n\n"
                "Vou diagnosticar a causa provável no clima de Floripa e indicar apenas tratamentos seguros para os cães (como óleo de neem, sabão de potássio ou ajuste de pH/drenagem).",
            )
            return

        env = self.db.get_active_environment(chat_id)
        problem_id = self.db.create_problem(
            chat_id=chat_id,
            environment_id=env,
            title=f"SOS Planta: {symptom[:65]}",
            description=symptom,
        )
        try:
            self.db.log_garden_care(
                plant_name=symptom[:60],
                action_type="SOS Planta",
                status="open",
                notes=symptom,
                chat_id=chat_id,
            )
        except PetSafeViolationError as exc:
            await self._reply_formatted(update.effective_message, f"🚫 **{exc}**")
            return
        thread_id = getattr(update.effective_message, "message_thread_id", None)
        self._spawn_background(
            self._dispatch_research_task(
                bot=context.bot,
                chat_id=chat_id,
                thread_id=thread_id,
                agent_name="paisagista-jardim-floripa",
                user_message=(
                    f"SOS Planta #{problem_id} em Florianópolis/SC: {symptom}\n"
                    "Diagnostique as causas mais prováveis (umidade, fungo, praga, pH do mirtilo, drenagem) "
                    "e recomende apenas tratamentos 100% pet-safe para cães com produtos reais compráveis em Floripa."
                ),
                environment_id=env,
                problem_id=problem_id,
                conversational=True,
            )
        )

    async def cmd_ambiente(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Abre seleção interativa do ambiente em foco."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        current = self.db.get_active_environment(chat_id)
        await self._reply_formatted(
            update.effective_message,
            f"🏠 **Ambiente atual:** `{current}`\nEscolha qual ambiente ficará em foco para suas próximas fotos e pesquisas:",
            reply_markup=build_environments_markup(self.settings.repo_root),
        )

    async def cmd_problema(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Registra um problema da casa e aciona o agente solucionador-problemas-casa."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return

        description = " ".join(context.args or []).strip()
        if not description:
            await self._reply_formatted(
                update.effective_message,
                "🔧 Descreva o problema após o comando, ou envie uma foto com legenda.\n"
                "**Exemplo:** `/problema parede externa do quintal está descascando com umidade perto do chão`",
            )
            return

        env = self.db.get_active_environment(chat_id)
        title = description[:80]
        problem_id = self.db.create_problem(
            chat_id=chat_id,
            environment_id=env,
            title=title,
            description=description,
        )
        self.db.log_conversation(
            chat_id=chat_id,
            role="user",
            message_text=f"/problema {description}",
            environment_id=env,
        )

        thread_id = getattr(update.effective_message, "message_thread_id", None)
        self._spawn_background(
            self._dispatch_research_task(
                bot=context.bot,
                chat_id=chat_id,
                thread_id=thread_id,
                agent_name="solucionador-problemas-casa",
                user_message=(
                    f"Problema #{problem_id} no ambiente `{env}`: {description}\n"
                    "Pesquise causa raiz e proponha 2 a 3 opções de solução/reforma com materiais reais, "
                    "faixa de preço e segurança DIY × profissional."
                ),
                environment_id=env,
                problem_id=problem_id,
                conversational=False,
            )
        )

    async def cmd_problemas(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Lista problemas em aberto ou em andamento na casa."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return

        items = [p for p in self.db.list_problems(limit=15) if p["status"] != "resolved"]
        if not items:
            await self._reply_formatted(
                update.effective_message,
                "✅ Nenhum problema pendente no momento! Use `/problema <descrição>` ou mande uma foto se surgir algo.",
            )
            return

        lines = ["🔧 **Problemas abertos / em andamento:**"]
        for p in items[:10]:
            lines.append(f"- **#{p['id']}** `{p['environment_id']}` ({p['status']}): {p['title']}")
        await self._reply_formatted(
            update.effective_message,
            "\n".join(lines),
            reply_markup=build_main_menu_markup(),
        )

    async def cmd_sugestoes(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Envia até 3 cards pendentes de sugestões pesquisadas com materiais reais."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return
        thread_id = getattr(update.effective_message, "message_thread_id", None)
        await self._send_pending_suggestions(context.bot, chat_id, thread_id, limit=3)

    async def _send_pending_suggestions(
        self,
        bot: Any,
        chat_id: int,
        thread_id: Optional[int],
        limit: int = 3,
    ) -> None:
        """Entrega sugestões pendentes como cards individuais com botões inline."""
        pending = self.db.list_suggestions(status="pending", limit=limit)
        if not pending:
            await self._send_text(
                bot,
                chat_id,
                "💡 Nenhuma sugestão pendente na fila agora.\n"
                "Use `/pesquisar <ambiente ou ideia>` ou clique em **Pesquisar Materiais** para gerar novas sugestões agora.",
                thread_id=thread_id,
                reply_markup=build_main_menu_markup(),
            )
            return

        for sug in pending:
            rows = [
                [
                    InlineKeyboardButton(btn["text"], callback_data=btn["callback_data"])
                    for btn in row
                ]
                for row in build_suggestion_keyboard(int(sug["id"]))
            ]
            await self._send_text(
                bot,
                chat_id,
                format_suggestion_card_text(sug),
                thread_id=thread_id,
                reply_markup=InlineKeyboardMarkup(rows),
            )
            self.db.mark_suggestion_notified(int(sug["id"]))

    async def cmd_pesquisar(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Dispara sob demanda uma pesquisa de soluções com materiais reais."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None:
            return

        query_text = " ".join(context.args or []).strip()
        env = self.db.get_active_environment(chat_id)
        if not query_text:
            query_text = (
                f"Pesquise 3 sugestões práticas de melhoria com materiais reais compráveis em Florianópolis/BR "
                f"para o ambiente `{env}` (orçamento R$ 1.500–5.000, casa própria com cachorros)."
            )
            agent = "sugestor-ambientes-materiais"
        else:
            agent = route_specialist_for_message(query_text, has_photo=False)

        self.db.log_conversation(
            chat_id=chat_id,
            role="user",
            message_text=f"/pesquisar {query_text}",
            environment_id=env,
        )
        thread_id = getattr(update.effective_message, "message_thread_id", None)
        self._spawn_background(
            self._dispatch_research_task(
                bot=context.bot,
                chat_id=chat_id,
                thread_id=thread_id,
                agent_name=agent,
                user_message=query_text,
                environment_id=env,
            )
        )

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Baixa fotos enviadas no Telegram para assets/ e pergunta qual especialista acionar."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None or not update.effective_message.photo:
            return

        env = self.db.get_active_environment(chat_id)
        caption = (update.effective_message.caption or "").strip()
        is_problem = any(
            w in caption.lower()
            for w in ("problema", "mofo", "infiltr", "vazamento", "trinca", "rachad", "quebr", "consert", "praga")
        )

        target_dir = (
            self.settings.repo_root / "assets" / "problemas"
            if is_problem
            else self.settings.repo_root / "assets" / "fotos-antes" / sanitize_slug(env)
        )
        target_dir.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        file_path = target_dir / f"{stamp}-telegram.jpg"
        tg_file = await update.effective_message.photo[-1].get_file()
        await tg_file.download_to_drive(custom_path=str(file_path))

        title = caption[:80] if caption else f"Foto recebida ({env})"
        problem_id = self.db.create_problem(
            chat_id=chat_id,
            environment_id=env,
            title=title,
            description=caption or "Análise visual solicitada a partir de foto enviada pelo Telegram.",
            photo_path=str(file_path),
        )
        self.db.log_conversation(
            chat_id=chat_id,
            role="user",
            message_text=caption or "[foto enviada]",
            environment_id=env,
            photo_path=str(file_path),
        )

        await self._reply_formatted(
            update.effective_message,
            f"📸 Foto salva em `{file_path.relative_to(self.settings.repo_root)}` (registro **#{problem_id}** · ambiente `{env}`).\n"
            "Como você quer que eu analise essa foto?",
            reply_markup=build_photo_action_markup(problem_id),
        )

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Encaminha conversas livres ao subagente pesquisador mais adequado."""
        chat_id = await self._guard_chat(update)
        if chat_id is None or update.effective_message is None or not update.effective_message.text:
            return

        text = update.effective_message.text.strip()
        env = self.db.get_active_environment(chat_id)
        agent = route_specialist_for_message(text, has_photo=False)

        self.db.log_conversation(
            chat_id=chat_id,
            role="user",
            message_text=text,
            environment_id=env,
        )
        thread_id = getattr(update.effective_message, "message_thread_id", None)
        self._spawn_background(
            self._dispatch_research_task(
                bot=context.bot,
                chat_id=chat_id,
                thread_id=thread_id,
                agent_name=agent,
                user_message=text,
                environment_id=env,
            )
        )

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Trata todos os cliques de botão inline aplicando confirmação + deleção do card original."""
        query = update.callback_query
        if query is None:
            return
        chat_id = await self._guard_chat(update)
        if chat_id is None:
            await query.answer("Acesso restrito.", show_alert=True)
            return

        data = (query.data or "").strip()
        thread_id = getattr(query.message, "message_thread_id", None) if query.message else None
        parts = data.split(":")

        # 1. Navegação de menu
        if parts[0] == "menu":
            action = parts[1] if len(parts) > 1 else "home"
            if action == "home":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="🏠 Abrindo Menu Principal do Minha Casa.",
                    follow_up_text=self._build_status_text(chat_id),
                    follow_up_markup=build_main_menu_markup(),
                )
            elif action == "garden":
                digest_text, digest_markup = self._build_garden_digest_payload()
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="🌿 Abrindo resumo de Jardim, Sazonalidade & Poda (Floripa).",
                    follow_up_text=digest_text,
                    follow_up_markup=digest_markup,
                )
            elif action == "calendar":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="📅 Abrindo Calendário de 12 Meses para Floripa.",
                    follow_up_text=format_12_month_calendar_summary(datetime.now().month),
                    follow_up_markup=InlineKeyboardMarkup(
                        [
                            [
                                InlineKeyboardButton("🌿 Voltar ao Jardim", callback_data="menu:garden"),
                                InlineKeyboardButton("🏠 Menu Principal", callback_data="menu:home"),
                            ]
                        ]
                    ),
                )
            elif action == "supplies":
                sup_text, sup_markup = self._build_supplies_payload()
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="🧪 Abrindo Lista Rápida de Insumos em Casa.",
                    follow_up_text=sup_text,
                    follow_up_markup=sup_markup,
                )
            elif action == "environments":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="🏠 Escolha o ambiente em foco abaixo.",
                    follow_up_text="Selecione o ambiente ativo para suas fotos e pesquisas:",
                    follow_up_markup=build_environments_markup(self.settings.repo_root),
                )
            elif action == "problem_help":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="🔧 Modo Relato de Problema selecionado.",
                    follow_up_text=(
                        "Me mande agora uma **foto com legenda** ou digite `/problema <o que está acontecendo>`.\n"
                        "**Ex.:** `/problema mofo voltando na parede do muro perto da torneira`\n\n"
                        "Vou pesquisar a causa raiz e trazer soluções práticas com materiais reais."
                    ),
                )
            elif action == "suggestions":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="💡 Buscando sugestões com materiais reais pendentes na fila.",
                )
                await self._send_pending_suggestions(context.bot, chat_id, thread_id, limit=3)
            elif action == "problems_list":
                items = [p for p in self.db.list_problems(limit=10) if p["status"] != "resolved"]
                summary = (
                    "\n".join(f"• #{p['id']} [{p['environment_id']}] ({p['status']}): {p['title']}" for p in items)
                    if items
                    else "✅ Nenhum problema aberto no momento."
                )
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="📋 Lista de problemas consultada.",
                    follow_up_text=f"🔧 Problemas atuais:\n{summary}",
                    follow_up_markup=build_main_menu_markup(),
                )
            elif action == "status":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="📊 Status atualizado do projeto Minha Casa.",
                    follow_up_text=self._build_status_text(chat_id),
                    follow_up_markup=build_main_menu_markup(),
                )
            elif action == "research_now":
                env = self.db.get_active_environment(chat_id)
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"🔍 Pesquisa de soluções com materiais reais disparada para `{env}`.",
                )
                self._spawn_background(
                    self._dispatch_research_task(
                        bot=context.bot,
                        chat_id=chat_id,
                        thread_id=thread_id,
                        agent_name="sugestor-ambientes-materiais",
                        user_message=(
                            f"Pesquise 3 soluções práticas com materiais reais compráveis em Florianópolis/BR "
                            f"para o ambiente `{env}` (faixa R$ 1.500–5.000, casa própria, 100% pet-safe para cães)."
                        ),
                        environment_id=env,
                    )
                )
            return

        # 2. Troca de ambiente ativo
        if parts[0] == "env" and len(parts) == 3 and parts[1] == "set":
            new_env = parts[2]
            self.db.set_active_environment(chat_id, new_env)
            await confirm_and_delete_callback_message(
                query,
                confirmation_text=f"✅ Ambiente ativo alterado para `{new_env}`.",
                follow_up_text=f"Pronto! Suas próximas fotos e perguntas vão direto para `{new_env}`.",
                follow_up_markup=build_main_menu_markup(),
            )
            return

        # 3. Curadoria de sugestões com materiais reais
        if parts[0] == "sug" and len(parts) == 3:
            action, raw_id = parts[1], parts[2]
            sug_id = int(raw_id)
            sug = self.db.get_suggestion(sug_id)
            title = sug["title"] if sug else f"#{sug_id}"
            env = sug["environment_id"] if sug else self.db.get_active_environment(chat_id)

            if action == "approve":
                self.db.update_suggestion_status(sug_id, "approved", "Aprovada via Telegram para o Sprint")
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"✅ Sugestão #{sug_id} APROVADA para o Sprint: {title}",
                )
            elif action == "save":
                self.db.update_suggestion_status(sug_id, "saved", "Salva no backlog via Telegram")
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"📌 Sugestão #{sug_id} SALVA no backlog: {title}",
                )
            elif action == "reject":
                self.db.update_suggestion_status(sug_id, "rejected", "Descartada via Telegram")
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"❌ Sugestão #{sug_id} DESCARTADA: {title}",
                )
            elif action == "quote":
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"🔍 Cotação de fornecedores solicitada para a sugestão #{sug_id}: {title}",
                )
                self._spawn_background(
                    self._dispatch_research_task(
                        bot=context.bot,
                        chat_id=chat_id,
                        thread_id=thread_id,
                        agent_name="pesquisador-precos-fornecedores",
                        user_message=(
                            f"Faça uma cotação em 3 faixas (econômica, equilibrada, premium) em lojas/viveiros "
                            f"da Grande Florianópolis e e-commerce BR para os materiais da sugestão #{sug_id}: "
                            f"{title} — {sug.get('summary', '') if sug else ''} "
                            f"Materiais: {json.dumps(sug.get('materials', []), ensure_ascii=False) if sug else '[]'}"
                        ),
                        environment_id=env,
                    )
                )
            return

        # 4. Análise de foto por foco escolhido
        if parts[0] == "photo" and len(parts) == 3:
            agent_name, prob_id = parts[1], int(parts[2])
            problem = self.db.get_problem(prob_id)
            if not problem:
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"⚠️ Registro #{prob_id} não encontrado.",
                )
                return

            focus_labels = {
                "solucionador-problemas-casa": "soluções e reformas",
                "paisagista-jardim-floripa": "paisagismo pet-safe",
                "curador-decoracao-espacial": "decoração e materiais reais",
                "pesquisador-precos-fornecedores": "pesquisa de materiais e preços",
            }
            focus_desc = focus_labels.get(agent_name, "análise visual")
            await confirm_and_delete_callback_message(
                query,
                confirmation_text=f"📸 Analisando sua foto com foco em **{focus_desc}**...",
            )
            photo_path = Path(problem["photo_path"]) if problem.get("photo_path") else None
            self._spawn_background(
                self._dispatch_research_task(
                    bot=context.bot,
                    chat_id=chat_id,
                    thread_id=thread_id,
                    agent_name=agent_name,
                    user_message=(
                        f"Analise a foto do ambiente `{problem['environment_id']}` (registro #{prob_id}). "
                        f"Contexto do usuário: {problem['description']}. "
                        "Pesquise e proponha soluções concretas com materiais reais, marcas/especificações e faixa de preço."
                    ),
                    environment_id=problem["environment_id"],
                    photo_path=photo_path,
                    problem_id=prob_id,
                    conversational=True,
                )
            )
            return

        # 5. Ações em problemas
        if parts[0] == "prob" and len(parts) == 3:
            action, prob_id = parts[1], int(parts[2])
            problem = self.db.get_problem(prob_id)
            title = problem["title"] if problem else f"#{prob_id}"
            if action == "resolve":
                self.db.set_problem_status(prob_id, "resolved")
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"✅ Problema #{prob_id} marcado como RESOLVIDO: {title}",
                )
            elif action == "quote" and problem:
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"💰 Cotando materiais reais para o problema #{prob_id}: {title}",
                )
                self._spawn_background(
                    self._dispatch_research_task(
                        bot=context.bot,
                        chat_id=chat_id,
                        thread_id=thread_id,
                        agent_name="pesquisador-precos-fornecedores",
                        user_message=(
                            f"Cote em 3 faixas de preço (Grande Florianópolis + online BR) os materiais para resolver "
                            f"o problema #{prob_id}: {problem['description']}\n"
                            f"Solução anterior: {(problem.get('solution_summary') or '')[:1000]}"
                        ),
                        environment_id=problem["environment_id"],
                    )
                )
            return

        # 6. Ações rápidas de jardinagem (aviso de sábado / poda / adubação)
        if parts[0] == "garden" and len(parts) == 3:
            action, slug = parts[1], parts[2]
            if action == "done":
                self.db.log_garden_care(
                    plant_name=slug,
                    action_type="Rotina / Cuidado concluído",
                    status="done",
                    notes="Confirmado via botão rápido no Telegram.",
                    chat_id=chat_id,
                )
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"✅ Registrado no diário do jardim: `{slug}` marcado como **feito**!",
                )
            elif action == "snooze":
                self.db.log_garden_care(
                    plant_name=slug,
                    action_type="Adiado 1 semana",
                    status="snoozed",
                    notes="Adiado para o próximo sábado às 10h.",
                    chat_id=chat_id,
                )
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"⏰ Combinado! `{slug}` adiado — volto a lembrar no **próximo sábado às 10h**.",
                )
            return

        # 7. Alternância de estoque de insumos
        if parts[0] == "supply" and len(parts) == 3 and parts[1] == "toggle":
            updated = self.db.toggle_garden_supply(int(parts[2]))
            if updated:
                status_label = "✅ Tenho em casa" if updated["status"] == "ok" else "🛒 Acabando"
                sup_text, sup_markup = self._build_supplies_payload()
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text=f"🧪 **{updated['name']}** atualizado para **{status_label}**.",
                    follow_up_text=sup_text,
                    follow_up_markup=sup_markup,
                )
            else:
                await confirm_and_delete_callback_message(
                    query,
                    confirmation_text="⚠️ Insumo não encontrado.",
                )
            return

        await confirm_and_delete_callback_message(
            query,
            confirmation_text=f"ℹ️ Ação recebida ({data}).",
        )


def build_application(settings: Settings) -> Application:
    """Constrói e registra todos os handlers da aplicação python-telegram-bot."""
    if not settings.bot_token or settings.bot_token == "seu_token_do_botfather_aqui":
        raise RuntimeError(
            "Configure MINHA_CASA_BOT_TOKEN no arquivo .env antes de iniciar o bot."
        )

    db = MinhaCasaDB(settings.db_path)
    controller = MinhaCasaBotApp(settings=settings, db=db)

    app = ApplicationBuilder().token(settings.bot_token).build()
    app.add_handler(CommandHandler(["start", "menu", "ajuda", "help"], controller.cmd_start))
    app.add_handler(CommandHandler("status", controller.cmd_status))
    app.add_handler(CommandHandler(["jardim", "poda"], controller.cmd_jardim))
    app.add_handler(CommandHandler("calendario", controller.cmd_calendario))
    app.add_handler(CommandHandler("sos", controller.cmd_sos))
    app.add_handler(CommandHandler("insumos", controller.cmd_insumos))
    app.add_handler(CommandHandler("ambiente", controller.cmd_ambiente))
    app.add_handler(CommandHandler("problema", controller.cmd_problema))
    app.add_handler(CommandHandler("problemas", controller.cmd_problemas))
    app.add_handler(CommandHandler("sugestoes", controller.cmd_sugestoes))
    app.add_handler(CommandHandler("pesquisar", controller.cmd_pesquisar))
    app.add_handler(CallbackQueryHandler(controller.handle_callback))
    app.add_handler(MessageHandler(filters.PHOTO, controller.handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, controller.handle_text))
    return app


def main() -> None:
    """Ponto de entrada CLI para rodar o Bot dedicado do Telegram em modo polling com /health loopback."""
    settings = load_settings()
    configure_bot_logging(settings.repo_root / "logs" / "bot.log")
    logger.info(
        "Iniciando Bot Minha Casa (@%s, db=%s, health_port=%s)...",
        settings.bot_username,
        settings.db_path,
        settings.health_port,
    )
    health_server = BotHealthServer(
        bot_username=settings.bot_username,
        port=settings.health_port,
    )
    try:
        health_server.start()
    except OSError as exc:
        logger.warning("Não foi possível iniciar /health na porta %s: %s", settings.health_port, exc)

    app = build_application(settings)
    try:
        app.run_polling(drop_pending_updates=False)
    finally:
        health_server.stop()


if __name__ == "__main__":
    main()
