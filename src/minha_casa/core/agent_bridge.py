"""Ponte assíncrona entre o Bot Telegram e os subagentes pesquisadores do Antigravity CLI."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from minha_casa.core.config import Settings

SPECIALIST_DESCRIPTIONS: Dict[str, str] = {
    "solucionador-problemas-casa": "Solucionador de Problemas & Reformas",
    "arquiteto-reformas-diy": "Arquiteto de Pequenas Reformas & DIY",
    "curador-decoracao-espacial": "Curador de Decoração & Espaço",
    "paisagista-jardim-floripa": "Paisagista & Jardinagem Floripa (Pet-Safe)",
    "pesquisador-precos-fornecedores": "Pesquisador de Preços & Fornecedores",
    "sugestor-ambientes-materiais": "Sugestor de Ambientes com Materiais Reais",
    "po-orchestrator": "PO Orchestrator — Minha Casa",
}


def route_specialist_for_message(
    text: str,
    has_photo: bool = False,
    force_agent: Optional[str] = None,
) -> str:
    """Seleciona automaticamente o subagente pesquisador mais adequado para o texto/foto recebido."""
    if force_agent and force_agent in SPECIALIST_DESCRIPTIONS:
        return force_agent

    lowered = (text or "").lower()

    if any(
        kw in lowered
        for kw in (
            "problema",
            "infiltração",
            "infiltracao",
            "mofo",
            "bolor",
            "vazamento",
            "rachadura",
            "trinca",
            "emperr",
            "descasc",
            "goteira",
            "umidade",
            "escorreg",
            "cheiro",
            "ralo",
            "consert",
            "quebr",
            "praga",
            "fungo",
            "cochonilha",
        )
    ):
        return "solucionador-problemas-casa"

    if any(
        kw in lowered
        for kw in (
            "planta",
            "jardim",
            "horta",
            "vaso",
            "substrato",
            "adubo",
            "poda",
            "rega",
            "grama",
            "quintal",
            "paisagismo",
            "temper",
            "folha",
        )
    ):
        return "paisagista-jardim-floripa"

    if any(
        kw in lowered
        for kw in (
            "preço",
            "preco",
            "cotação",
            "cotacao",
            "onde comprar",
            "loja",
            "fornecedor",
            "viveiro",
            "quanto custa",
            "orçamento",
            "orcamento",
        )
    ):
        return "pesquisador-precos-fornecedores"

    if any(
        kw in lowered
        for kw in (
            "decora",
            "cor ",
            "paleta",
            "móvel",
            "movel",
            "tapete",
            "cortina",
            "quadro",
            "ilumina",
            "abajur",
            "luminária",
            "luminaria",
            "antes e depois",
            "simula",
        )
    ):
        return "curador-decoracao-espacial"

    if any(
        kw in lowered
        for kw in (
            "reforma",
            "pintar",
            "pintura",
            "tinta",
            "piso",
            "muro",
            "parede",
            "rejunte",
            "deck",
            "pergolado",
            "prateleira",
            "elétrica",
            "eletrica",
            "torneira",
        )
    ):
        return "arquiteto-reformas-diy"

    if has_photo:
        return "solucionador-problemas-casa"

    return "po-orchestrator"


def load_house_state_summary(repo_root: Path) -> str:
    """Lê um resumo seguro do estado atual da casa em data/casa_estado.json."""
    state_file = repo_root / "data" / "casa_estado.json"
    if not state_file.exists():
        return "Casa própria em Florianópolis/SC; tem cachorro(s) (100% plantas pet-safe, zero torta de mamona)."
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "Casa própria em Florianópolis/SC; tem cachorro(s) (100% plantas pet-safe)."

    perfil = data.get("perfil_imovel", {})
    restricoes = "; ".join(perfil.get("restricoes_criticas", []))
    return (
        f"Imóvel: {perfil.get('tipo', 'Casa própria')} em {data.get('projeto', {}).get('cidade_clima', 'Florianópolis/SC')}. "
        f"Orçamento sprint: R$ {perfil.get('orcamento_sprint_min_brl', 1500)}–{perfil.get('orcamento_sprint_max_brl', 5000)}. "
        f"Restrições obrigatórias: {restricoes}"
    )


def build_solution_prompt(
    settings: Settings,
    agent_name: str,
    user_message: str,
    environment_id: str,
    photo_path: Optional[Path] = None,
    recent_history: Optional[List[Dict[str, Any]]] = None,
    conversational: bool = True,
) -> str:
    """Monta prompt natural de conversa com pesquisa de soluções e materiais reais para o Telegram."""
    skill_path = settings.repo_root / ".agents" / "skills" / agent_name / "SKILL.md"
    house_summary = load_house_state_summary(settings.repo_root)

    history_lines: List[str] = []
    for entry in (recent_history or [])[-10:]:
        role = "Tito" if entry.get("role") == "user" else "Você"
        snippet = str(entry.get("message_text", "")).strip().replace("\n", " ")[:400]
        history_lines.append(f"- {role}: {snippet}")
    history_block = "\n".join(history_lines) if history_lines else "- (início de conversa)"

    photo_block = (
        f"\nFoto enviada pelo usuário (LEIA esta imagem antes de responder): {photo_path}"
        if photo_path
        else ""
    )

    style_block = (
        "ESTILO DA RESPOSTA (FLUXO DE CONVERSA NATURAL):\n"
        "- Converse de forma leve, direta e acolhedora no Telegram, como um especialista de confiança ajudando na casa.\n"
        "- NÃO despeje um plano formal gigante se o Tito estiver apenas trocando ideia, tirando uma dúvida ou começando um assunto: responda direto ao ponto e, se faltar detalhe importante (ex.: foto, medida, sol), faça 1 ou 2 perguntas rápidas para continuar a conversa.\n"
        "- Só monte passo a passo detalhado ou lista completa de compras quando ele pedir um plano/orçamento ou quando já houver contexto suficiente para resolver um problema concreto.\n"
        "- NUNCA mencione nomes internos de subagentes, skills, prompts ou arquivos técnicos do repositório na resposta."
        if conversational
        else "ESTILO DA RESPOSTA (SOLUÇÃO ESTRUTURADA E CONVERSACIONAL):\n"
        "- Responda em tom natural e objetivo, organizando a solução com opções claras e materiais reais.\n"
        "- NUNCA mencione nomes internos de subagentes, skills ou arquivos técnicos na resposta."
    )

    return (
        f"Você é o Cuidador da Casa do Tito no Telegram, aplicando silenciosamente a especialidade "
        f"descrita em `{skill_path}` (sem mencionar essa skill ou o nome do subagente na resposta).\n\n"
        f"CONTEXTO DA CASA:\n{house_summary}\n"
        f"Ambiente em foco: `{environment_id}`.{photo_block}\n\n"
        f"HISTÓRICO RECENTE DA CONVERSA:\n{history_block}\n\n"
        f"MENSAGEM DO TITO:\n{user_message}\n\n"
        f"{style_block}\n\n"
        "REGRAS OBRIGATÓRIAS (MODO PESQUISADOR DE SOLUÇÕES REAIS):\n"
        "1. Sempre que recomendar produtos, plantas ou materiais, pesquise e cite MATERIAIS REAIS compráveis "
        "no Brasil / Grande Florianópolis (marca/linha/especificação, faixa de preço em R$ e onde encontrar).\n"
        "2. Respeite o clima úmido/litorâneo de Florianópolis e a trava 100% PET-SAFE para cães "
        "(zero plantas tóxicas ao alcance, zero torta de mamona).\n"
        "3. Se envolver risco elétrico/estrutural/altura, sinalize claramente `⚠️ REQUER PROFISSIONAL`.\n"
        "4. Responda em português do Brasil, bem formatado em Markdown limpo (sem exagerar no tamanho), "
        "sem alterar código-fonte nem executar commits."
    )


def strip_ansi(text: str) -> str:
    """Remove códigos ANSI de saída de terminal para exibir texto limpo no Telegram."""
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text or "").strip()


async def run_agent_async(
    settings: Settings,
    agent_name: str,
    user_message: str,
    environment_id: str,
    photo_path: Optional[Path] = None,
    recent_history: Optional[List[Dict[str, Any]]] = None,
    timeout_seconds: int = 420,
    conversational: bool = True,
) -> str:
    """Executa o subagente pesquisador via agy.exe --print em subprocesso assíncrono."""
    if not settings.agy_path.exists():
        return (
            "Não encontrei o executável local do assistente configurado no `.env`. "
            "Verifique a variável `MINHA_CASA_AGY_PATH`."
        )

    prompt = build_solution_prompt(
        settings=settings,
        agent_name=agent_name,
        user_message=user_message,
        environment_id=environment_id,
        photo_path=photo_path,
        recent_history=recent_history,
        conversational=conversational,
    )

    cmd = [
        str(settings.agy_path),
        "--print",
        prompt,
        "--add-dir",
        str(settings.obsidian_vault),
        "--mode",
        "auto",
        "--effort",
        settings.agy_effort,
        "--print-timeout",
        settings.agy_timeout,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(settings.repo_root),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(), timeout=timeout_seconds
        )
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        return (
            f"⏱️ Essa pesquisa demorou mais que o limite ({timeout_seconds}s). "
            "Pode me mandar um recorte mais direto ou dividir em duas perguntas?"
        )

    output = strip_ansi(stdout_bytes.decode("utf-8", errors="replace"))
    if proc.returncode != 0 and not output:
        err_text = strip_ansi(stderr_bytes.decode("utf-8", errors="replace"))
        return f"⚠️ Tive um erro ao pesquisar agora (código {proc.returncode}): {err_text[:600]}"

    return output or "Concluí a consulta, mas não veio texto de resposta. Pode tentar novamente?"
