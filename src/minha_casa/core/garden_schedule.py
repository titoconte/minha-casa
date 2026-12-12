"""Motor de sazonalidade, clima real de Florianópolis, janelas de poda e resumo de sábado 10h."""

from __future__ import annotations

import json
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
            headers={"User-Agent": "MinhaCasa-GardenDigest/1.0"},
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
    """Retorna orientações sazonais calibradas para o microclima de Florianópolis no mês informado."""
    month_name = MONTH_NAMES_PT.get(month, f"Mês {month}")
    if month in (12, 1, 2, 3):
        return {
            "month_name": month_name,
            "season": "Verão (Calor + Chuva + Umidade)",
            "focus": (
                "Checar drenagem dos vasos, evitar molhar folhas à noite (oídio/fungos) e "
                "monitorar rega diária no tomate-cereja suspenso, Mirtilo e Amora em dias quentes."
            ),
            "fertilizer_tip": (
                "Adubação pet-safe ativa (a cada 30 dias): Húmus de Minhoca, Forth Bokashi (sem mamona), "
                "Forth Flores nas 15 indoor e Forth Frutas no Mirtilo/Amora."
            ),
        }
    if month in (4, 5, 6, 7, 8):
        is_fruit_pruning = month in (7, 8)
        return {
            "month_name": month_name,
            "season": (
                "Fim do Inverno (Janela de Poda Principal)"
                if is_fruit_pruning
                else "Outono / Inverno (Dias Curtos + Vento Sul)"
            ),
            "focus": (
                "Reduzir a frequência de rega, pausar adubações pesadas e proteger vasos expostos ao vento sul."
            ),
            "fertilizer_tip": (
                "Manter adubação leve; aproveitar para reforçar cobertura de casca de pínus no solo ácido do Mirtilo (pH 4,5–5,2)."
            ),
        }
    return {
        "month_name": month_name,
        "season": "Primavera (Explosão de Brotação & Flores)",
        "focus": (
            "Retomar adubação orgânica pet-safe, acompanhar floração das 15 flores indoor e "
            "a brotação nova do Mirtilo e do Pé de Amora."
        ),
        "fertilizer_tip": (
            "Reforçar Húmus de Minhoca, Forth Bokashi pet-safe, Forth Flores (indoor) e Forth Frutas (Mirtilo/Amora — zero torta de mamona)."
        ),
    }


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


def build_saturday_garden_digest(
    reference_date: Optional[datetime] = None,
    weather: Optional[WeatherSnapshot] = None,
    low_supplies: Optional[List[str]] = None,
    recent_care_logs: Optional[List[Dict[str, Any]]] = None,
    portal_url: str = "https://minha-casa-git-main-titoconte-5652s-projects.vercel.app/",
) -> str:
    """Monta o resumo semanal de sábado às 10h calibrado para Florianópolis e 100% Pet-Safe."""
    now = reference_date or datetime.now()
    season = describe_floripa_season(now.month)
    weather_lines = evaluate_weather_guidance(weather)
    pruning_lines = evaluate_pruning_alerts(now.month)

    lines: List[str] = [
        f"🌿 **Resumo de Jardim — Sábado ({now.strftime('%d/%m/%Y')})**",
        f"📅 **{season['month_name']} · {season['season']}**",
        "",
        "### 🌦️ Clima & Rotina em Floripa",
        *[f"- {item}" for item in weather_lines],
        f"- **Foco da estação:** {season['focus']}",
        "",
        "### ✂️ Poda & Adubação (100% Pet-Safe)",
        *[f"- {item}" for item in pruning_lines],
        f"- **Adubação & Solo:** {season['fertilizer_tip']}",
        "- **🫐 Mirtilo (pH 4,5–5,2):** manter solo ácido (turfa/casca de pínus) — *zero calcário e zero torta de mamona*.",
    ]

    if low_supplies:
        supplies_preview = ", ".join(low_supplies[:6])
        lines.extend(
            [
                "",
                f"### 🛒 Insumos acabando ({len(low_supplies)})",
                f"- {supplies_preview}",
            ]
        )

    if recent_care_logs:
        last_item = recent_care_logs[0]
        lines.extend(
            [
                "",
                f"📖 **Último registro do diário:** {last_item.get('action_type')} em `{last_item.get('plant_name')}` ({str(last_item.get('created_at', ''))[:10]})",
            ]
        )

    lines.extend(
        [
            "",
            f"🔗 **Guia interativo completo:** {portal_url}",
            "📸 Viu folha amarela ou praga? Mande foto aqui com `/sos` para diagnóstico pet-safe.",
        ]
    )
    return "\n".join(lines)


def build_saturday_digest_keyboard(date_slug: str) -> List[List[Dict[str, str]]]:
    """Monta os botões rápidos do aviso de sábado para marcar conclusão ou adiar 1 semana."""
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
            {"text": "🧪 Ver Insumos", "callback_data": "menu:supplies"},
            {"text": "🏠 Menu Principal", "callback_data": "menu:home"},
        ],
    ]
