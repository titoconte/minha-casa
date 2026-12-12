"""Motor de sazonalidade (12 meses Floripa), clima real, trava pet-safe e resumo de sábado 10h."""

from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

FLORIPA_WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=-27.5954&longitude=-48.5480"
    "&daily=precipitation_sum,wind_speed_10m_max,temperature_2m_max,temperature_2m_min"
    "&past_days=3&forecast_days=3&timezone=America%2FSao_Paulo"
)

MONTH_NAMES_PT: Dict[int, str] = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}

# Padrões proibidos pela trava pet-safe para cães (bloqueia torta de mamona/ricina)
_NEGATED_PROHIBITION_RE = re.compile(
    r"\b(?:sem|zero|nao|nunca|jamais|proibid[oa]|evit(?:ar|e)|livre\s+de)\s+(?:uso\s+de\s+)?(?:torta\s+de\s+)?(?:mamona|ricinus|ricino)\b"
)
_BLOCKED_PET_SAFE_RE = re.compile(
    r"\b(?:torta\s+de\s+mamona|mamona|ricinus|ricino)\b"
)

# Calendário completo de 12 meses calibrado para o microclima de Florianópolis/SC (Cfa)
FLORIPA_12_MONTH_CALENDAR: Dict[int, Dict[str, str]] = {
    1: {
        "month_name": "Janeiro",
        "season": "Verão Úmido (Calor + Pancadas de Chuva)",
        "focus": "Checar drenagem dos vasos após tempestades, esvaziar pratinhos e regar bem cedo só na terra.",
        "climate_alert": "Alta umidade e calor: risco máximo de oídio/fungos nas folhas se molhar à noite.",
        "pruning_focus": "Apenas poda de limpeza em Mirtilo/Amora; beliscar pontas de ervas e flores murchas.",
        "fertilizer_tip": "Adubação pet-safe leve (30 dias): Húmus de Minhoca, Forth Bokashi (sem mamona) e Forth Flores/Frutas.",
        "saturday_tip": "Confira furos de drenagem e regue Mirtilo, Amora e tomate-cereja só de manhã cedo.",
    },
    2: {
        "month_name": "Fevereiro",
        "season": "Pico do Verão Úmido (Abafado + Fungos)",
        "focus": "Vistoriar folhas contra manchas de fungo/pulgão e manter solo do Mirtilo úmido sem encharcar.",
        "climate_alert": "Noites quentes e úmidas favorecem fungos; mantenha boa ventilação entre os vasos.",
        "pruning_focus": "Beliscar pontas de hortelã, citronela e pendentes indoor; só limpeza em Mirtilo/Amora.",
        "fertilizer_tip": "Manter Forth Frutas (Mirtilo/Amora) e Forth Flores (indoor) sem exagerar na dose no calor.",
        "saturday_tip": "Revise folhas por baixo (fungo/cochonilha) e recolha folhas caídas de espécies elevadas.",
    },
    3: {
        "month_name": "Março",
        "season": "Fim de Verão (Transição + Chuvas Fortes)",
        "focus": "Renovar substrato superficial (cobertura de casca de pínus no Mirtilo) e retirar ramos gastos do verão.",
        "climate_alert": "Ainda há pancadas fortes em Floripa: confira se nenhum vaso está retendo água na base.",
        "pruning_focus": "Poda leve de contenção em Alecrim, Tomilho, 7 Ervas e pendentes; Mirtilo/Amora só limpeza.",
        "fertilizer_tip": "Último reforço de adubação orgânica de verão (Húmus de Minhoca + Bokashi pet-safe).",
        "saturday_tip": "Limpe folhas secas pós-verão e confira se os tutores da Amora e do Mirtilo estão firmes.",
    },
    4: {
        "month_name": "Abril",
        "season": "Outono Inicial (Dias Mais Amenos)",
        "focus": "Espaçar gradualmente as regas (substrato seca mais devagar) e preparar vasos para frentes frias.",
        "climate_alert": "Primeiras entradas de vento sul: verifique vasos suspensos e estacas do quintal.",
        "pruning_focus": "Poda leve de manutenção em Alecrim/Tomilho; evitar poda drástica antes do inverno.",
        "fertilizer_tip": "Reduzir frequência para 45–60 dias com Húmus de Minhoca / Forth Bokashi (sem mamona).",
        "saturday_tip": "Faça o teste do dedo antes de regar — no outono de Floripa o excesso de água apodrece raízes.",
    },
    5: {
        "month_name": "Maio",
        "season": "Outono Frio (Vento Sul + Menos Sol)",
        "focus": "Proteger vasos mais sensíveis das rajadas de vento sul e reduzir regas nas flores indoor.",
        "climate_alert": "Frentes frias com vento sul podem tombar vasos altos e queimar folhas tenras.",
        "pruning_focus": "Apenas limpeza de folhas secas; preparar tesoura limpa para a janela de Julho/Agosto.",
        "fertilizer_tip": "Pausar adubações pesadas nas frutíferas; manter apenas cobertura de casca de pínus no Mirtilo.",
        "saturday_tip": "Cheque amarrações/tutores contra vento sul e regue apenas vasos realmente secos.",
    },
    6: {
        "month_name": "Junho",
        "season": "Inverno (Dormência + Dias Curtos)",
        "focus": "Regas bem espaçadas, reforço de casca de pínus no Mirtilo (pH 4,5–5,2) e colheita de gengibre.",
        "climate_alert": "Frio úmido + vento sul: nunca regue no fim da tarde e evite encharcar violetas/orquídeas.",
        "pruning_focus": "Aguardar Julho/Agosto para poda principal do Mirtilo e da Amora; colher gengibre maduro.",
        "fertilizer_tip": "Adubação pausada no inverno; apenas manter cobertura ácida natural no Mirtilo.",
        "saturday_tip": "Teste do dedo obrigatório antes de qualquer rega e proteja os vasos do vento sul.",
    },
    7: {
        "month_name": "Julho",
        "season": "Fim do Inverno (Janela de Poda Principal)",
        "focus": "Fazer a poda de formação/frutificação do Mirtilo e do Pé de Amora + selar cortes com canela em pó.",
        "climate_alert": "Vento sul gelado ainda é comum: pode em manhã seca e ensolarada.",
        "pruning_focus": "JANELA IDEAL para Mirtilo, Pé de Amora e Pimenteira! Selar cortes grossos com canela em pó.",
        "fertilizer_tip": "Manter adubação leve; reforçar turfa/casca de pínus no Mirtilo para segurar pH 4,5–5,2.",
        "saturday_tip": "Separe tesoura com álcool 70% e canela em pó: é hora da poda principal do Mirtilo e da Amora!",
    },
    8: {
        "month_name": "Agosto",
        "season": "Fim do Inverno (Janela de Poda Principal)",
        "focus": "Concluir a poda do Mirtilo e da Amora antes da brotação e revisar drenagem para as chuvas de primavera.",
        "climate_alert": "Vento sul forte típico de agosto (agosto ventoso em Floripa): tutorar frutíferas e vasos altos.",
        "pruning_focus": "Último mês ideal para poda principal de Mirtilo/Amora + contenção de Louro e Samambaia.",
        "fertilizer_tip": "Preparar solo para a primavera com cobertura de casca de pínus no Mirtilo e composto leve na Amora.",
        "saturday_tip": "Finalize podas pendentes do Mirtilo/Amora e reforce tutores contra os ventos de agosto.",
    },
    9: {
        "month_name": "Setembro",
        "season": "Primavera (Despertar & Explosão de Brotação)",
        "focus": "Retomar adubação orgânica pet-safe, acompanhar novos brotos do Mirtilo/Amora e floradas indoor.",
        "climate_alert": "Chuvas de primavera elevam umidade: observe brotos novos contra pulgões.",
        "pruning_focus": "Beliscar pontas de ervas e pendentes indoor para encher; em Mirtilo/Amora só limpeza.",
        "fertilizer_tip": "Retomar Húmus de Minhoca, Forth Bokashi (sem mamona), Forth Frutas e Forth Flores.",
        "saturday_tip": "Aplique o reforço de primavera pet-safe e cheque brotos novos de Mirtilo e Amora.",
    },
    10: {
        "month_name": "Outubro",
        "season": "Primavera Plena (Floração & Frutificação)",
        "focus": "Acompanhar flores/frutos do Mirtilo e da Amora, manter rega regular e adubar flores indoor.",
        "climate_alert": "Chuva + sol forte alternados: checar drenagem e aplicar óleo de neem só no fim da tarde se houver praga.",
        "pruning_focus": "Remover flores murchas (Calêndula/Violetas) e desbrotar tomate-cereja; Mirtilo/Amora sem poda pesada.",
        "fertilizer_tip": "Ciclo ativo a cada 30 dias com Forth Frutas, Forth Flores e Bokashi pet-safe (zero mamona).",
        "saturday_tip": "Cheque floração/frutos da Amora e do Mirtilo e limpe flores murchas das 15 flores indoor.",
    },
    11: {
        "month_name": "Novembro",
        "season": "Pré-Verão (Calor Crescente + Sol Forte)",
        "focus": "Aumentar atenção à rega matinal em vasos de sol pleno e checar sinais iniciais de fungo após chuvas.",
        "climate_alert": "Sol já esquenta forte em Floripa: proteger folhagens indoor de sol direto pela janela.",
        "pruning_focus": "Colheita contínua de temperos/quiabo e beliscão em ervas; Mirtilo/Amora apenas limpeza.",
        "fertilizer_tip": "Manter Húmus de Minhoca + Forth Frutas/Flores e farinha de casca de ovo nos tomates/pimentões.",
        "saturday_tip": "Regue de manhã cedo na terra e confira se Mirtilo e Amora estão segurando umidade no calor.",
    },
    12: {
        "month_name": "Dezembro",
        "season": "Verão (Calor + Chuva + Umidade)",
        "focus": "Checar drenagem dos vasos, evitar molhar folhas à noite (oídio/fungos) e monitorar rega diária em dias quentes.",
        "climate_alert": "Verão úmido em Floripa: priorize drenagem limpa e vigilância contra fungos após temporais.",
        "pruning_focus": "Apenas poda de limpeza em Mirtilo/Amora (poda principal em Jul/Ago); colheita contínua na horta.",
        "fertilizer_tip": "Adubação pet-safe ativa (a cada 30 dias): Húmus de Minhoca, Forth Bokashi (sem mamona), Forth Flores e Forth Frutas.",
        "saturday_tip": "Cheque drenagem, teste do dedo no Mirtilo/Amora e mantenha os pratinhos sem água parada.",
    },
}


class PetSafeViolationError(ValueError):
    """Exceção disparada quando um insumo/registro viola a trava pet-safe (ex.: torta de mamona)."""


def _normalize_text(text: str) -> str:
    """Remove acentos e converte para minúsculas para validação determinística da trava pet-safe."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.lower()


def validate_pet_safe_garden_input(*texts: str) -> None:
    """Bloqueia qualquer registro ou insumo contendo torta de mamona/ricina (altamente tóxica para cães)."""
    for raw in texts:
        if not raw:
            continue
        normalized = _normalize_text(raw)
        # Remove trechos explícitos de proibição ("sem mamona", "zero torta de mamona") antes de validar
        scrubbed = _NEGATED_PROHIBITION_RE.sub("", normalized)
        if _BLOCKED_PET_SAFE_RE.search(scrubbed):
            raise PetSafeViolationError(
                "Trava Pet-Safe ativada: 'torta de mamona' é proibida por ser altamente tóxica para cães. "
                "Use Húmus de Minhoca, Forth Bokashi (sem mamona) ou Forth Frutas/Flores."
            )


@dataclass(frozen=True)
class WeatherSnapshot:
    """Resumo climático simplificado de Florianópolis para ajustar o aviso de sábado."""

    rain_mm_window: float
    max_wind_kmh: float
    max_temp_c: Optional[float] = None
    min_temp_c: Optional[float] = None
    source: str = "open-meteo"


def fetch_floripa_weather(timeout_seconds: float = 5.0) -> Optional[WeatherSnapshot]:
    """Consulta a previsão de chuva e vento de Florianópolis via Open-Meteo com fallback silencioso."""
    try:
        req = urllib.request.Request(
            FLORIPA_WEATHER_URL,
            headers={"User-Agent": "MinhaCasa-GardenDigest/1.1"},
        )
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        daily = payload.get("daily") or {}
        rain_vals = [float(v) for v in (daily.get("precipitation_sum") or []) if v is not None]
        wind_vals = [float(v) for v in (daily.get("wind_speed_10m_max") or []) if v is not None]
        tmax_vals = [float(v) for v in (daily.get("temperature_2m_max") or []) if v is not None]
        tmin_vals = [float(v) for v in (daily.get("temperature_2m_min") or []) if v is not None]
        return WeatherSnapshot(
            rain_mm_window=round(sum(rain_vals), 1),
            max_wind_kmh=round(max(wind_vals) if wind_vals else 0.0, 1),
            max_temp_c=round(max(tmax_vals), 1) if tmax_vals else None,
            min_temp_c=round(min(tmin_vals), 1) if tmin_vals else None,
        )
    except Exception:
        return None


def describe_floripa_season(month: int) -> Dict[str, str]:
    """Retorna as orientações do calendário de 12 meses calibrado para Florianópolis no mês informado."""
    month_clamped = month if month in FLORIPA_12_MONTH_CALENDAR else 12
    return dict(FLORIPA_12_MONTH_CALENDAR[month_clamped])


def is_first_saturday_of_month(reference_date: datetime) -> bool:
    """Retorna True quando a data cai na primeira semana do mês (1º sábado, dias 1 a 7)."""
    return 1 <= reference_date.day <= 7


def evaluate_pruning_alerts(month: int) -> List[str]:
    """Gera alertas objetivos de janela de poda para o mês atual (destacando Mirtilo e Amora)."""
    alerts: List[str] = []
    if month in (7, 8):
        alerts.append(
            "✂️ **Época IDEAL de poda principal (Jul/Ago):** **Mirtilo** e **Pé de Amora** — "
            "faça a poda de formação/frutificação agora para bombarem na primavera! "
            "Sele cortes grossos com **canela em pó** (cicatrizante 100% pet-safe)."
        )
    else:
        alerts.append(
            "✂️ **Frutíferas (Mirtilo & Pé de Amora):** agora apenas **poda de limpeza** "
            "(galhos secos). A poda principal fica para **Julho/Agosto**."
        )

    if month in (9, 10, 11, 2, 3):
        alerts.append(
            "🌿 **Ervas & Pendentes Indoor:** belisque pontas de Manjericão, Hortelã, Alecrim, Tomilho "
            "e Peperômia-Scandens para ficarem cheias; retire flores murchas da Calêndula e Violetas."
        )
    else:
        alerts.append(
            "🌸 **Flores Indoor & Horta:** retire apenas folhas amareladas e hastes florais secas "
            "(na **Flor-de-Cera/Hoya**, nunca corte os cabinhos curtos das flores)."
        )
    return alerts


def evaluate_weather_guidance(weather: Optional[WeatherSnapshot]) -> List[str]:
    """Traduz chuva acumulada e rajadas de vento em ações concretas no jardim."""
    if weather is None:
        return [
            "🌦️ **Clima Floripa (modo offline):** faça o teste do dedo no substrato antes de regar "
            "e cheque proteção dos vasos caso entre vento sul."
        ]

    lines: List[str] = []
    if weather.rain_mm_window >= 25.0:
        lines.append(
            f"🌧️ **Chuva forte na semana ({weather.rain_mm_window:.0f} mm):** **pule a rega externa** hoje "
            "e cheque drenagem dos vasos, pratinhos sem água parada e sinais iniciais de fungo/oídio."
        )
    else:
        lines.append(
            f"☀️ **Chuva moderada/baixa ({weather.rain_mm_window:.0f} mm):** regue de manhã cedo só na terra "
            "(especialmente Tomate-cereja suspenso, Mirtilo e Amora)."
        )

    if weather.max_wind_kmh >= 35.0:
        lines.append(
            f"💨 **Alerta de vento forte ({weather.max_wind_kmh:.0f} km/h):** proteja vasos sensíveis "
            "e confira os tutores de **Mirtilo, Amora e Pimentão**."
        )
    return lines


def format_12_month_calendar_summary(current_month: Optional[int] = None) -> str:
    """Formata um guia compacto dos 12 meses de jardinagem em Florianópolis para consulta no Telegram."""
    active_month = current_month or datetime.now().month
    lines: List[str] = [
        "📅 **Calendário 12 Meses — Jardinagem Floripa (Pet-Safe)**",
        "🐾 *Trava ativa: zero torta de mamona em todos os meses.*",
        "",
    ]
    for month_num in range(1, 13):
        info = FLORIPA_12_MONTH_CALENDAR[month_num]
        marker = "👉 " if month_num == active_month else "• "
        lines.append(
            f"{marker}**{info['month_name']}** ({info['season']}): {info['saturday_tip']}"
        )
    return "\n".join(lines)


def build_saturday_garden_digest(
    reference_date: Optional[datetime] = None,
    weather: Optional[WeatherSnapshot] = None,
    low_supplies: Optional[List[str]] = None,
    recent_care_logs: Optional[List[Dict[str, Any]]] = None,
    portal_url: str = "https://minha-casa-git-main-titoconte-5652s-projects.vercel.app/",
    include_monthly_summary: Optional[bool] = None,
) -> str:
    """Monta o aviso de sábado 10h: curto nos sábados normais e com Resumo Mensal integrado no 1º sábado."""
    now = reference_date or datetime.now()
    season = describe_floripa_season(now.month)
    weather_lines = evaluate_weather_guidance(weather)
    is_monthly = (
        include_monthly_summary
        if include_monthly_summary is not None
        else is_first_saturday_of_month(now)
    )

    header = (
        f"🌿 **1º Sábado do Mês — Jardim & Resumo de {season['month_name']} ({now.strftime('%d/%m/%Y')})**"
        if is_monthly
        else f"🌿 **Check Rápido do Jardim — Sábado ({now.strftime('%d/%m/%Y')})**"
    )

    lines: List[str] = [
        header,
        f"📅 **{season['month_name']} · {season['season']}**",
        "",
        "### 🌦️ Hoje no Quintal (Floripa)",
        *[f"- {item}" for item in weather_lines],
        f"- **Prioridade do sábado:** {season['saturday_tip']}",
        "- **🫐 Mirtilo & 🍇 Amora:** solo ácido do Mirtilo (**pH 4,5–5,2** · casca de pínus/turfa) e zero torta de mamona.",
    ]

    # Se o usuário adiou o lembrete anterior, reforça gentilmente no topo
    if recent_care_logs and recent_care_logs[0].get("status") == "snoozed":
        snoozed = recent_care_logs[0]
        lines.append(
            f"- 🔁 **Adiado da semana passada:** `{snoozed.get('plant_name')}` — que tal matar hoje em 10 min?"
        )

    # No 1º sábado do mês (dias 1..7), inclui o resumo mensal completo sem enviar mensagem separada
    if is_monthly:
        pruning_lines = evaluate_pruning_alerts(now.month)
        lines.extend(
            [
                "",
                f"### 🗓️ Resumo Mensal — {season['month_name']} em Floripa",
                f"- **Foco do mês:** {season['focus']}",
                f"- **Alerta climático:** {season['climate_alert']}",
                *[f"- {item}" for item in pruning_lines],
                f"- **Adubação 100% Pet-Safe:** {season['fertilizer_tip']}",
            ]
        )
    elif now.month in (7, 8):
        # Em julho/agosto reforça a janela curta de poda principal mesmo nos sábados normais
        lines.append(
            "- ✂️ **Janela ativa (Jul/Ago):** época ideal de poda principal do **Mirtilo** e **Pé de Amora** (selar cortes com **canela em pó**)."
        )

    if low_supplies:
        supplies_preview = ", ".join(low_supplies[:4])
        extra = f" (+{len(low_supplies) - 4})" if len(low_supplies) > 4 else ""
        lines.extend(
            [
                "",
                f"🛒 **Insumos acabando ({len(low_supplies)}):** {supplies_preview}{extra}",
            ]
        )

    if recent_care_logs and recent_care_logs[0].get("status") != "snoozed":
        last_item = recent_care_logs[0]
        lines.append(
            f"📖 **Último registro:** {last_item.get('action_type')} em `{last_item.get('plant_name')}` ({str(last_item.get('created_at', ''))[:10]})"
        )

    lines.extend(
        [
            "",
            f"📱 **Guia & Checklist no quintal:** {portal_url}",
            "📸 Folha amarela ou praga? Mande foto com `/sos` (100% pet-safe).",
        ]
    )
    return "\n".join(lines)


def build_saturday_digest_keyboard(date_slug: str) -> List[List[Dict[str, str]]]:
    """Monta os botões rápidos do aviso de sábado para marcar conclusão, adiar ou abrir o calendário."""
    return [
        [
            {"text": "✅ Fiz a rotina de hoje", "callback_data": f"garden:done:rotina-{date_slug}"},
            {"text": "⏰ Adiar p/ próxima semana", "callback_data": f"garden:snooze:rotina-{date_slug}"},
        ],
        [
            {"text": "✂️ Registrei Poda", "callback_data": f"garden:done:poda-{date_slug}"},
            {"text": "🌱 Registrei Adubação", "callback_data": f"garden:done:adubacao-{date_slug}"},
        ],
        [
            {"text": "📅 Calendário 12 Meses", "callback_data": "menu:calendar"},
            {"text": "🧪 Ver Insumos", "callback_data": "menu:supplies"},
        ],
    ]
