"""Testes automatizados das atualizações de jardinagem, indoor, poda/sazonalidade e avisos de sábado 10h."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from minha_casa.bot.telegram_bot import MinhaCasaBotApp  # noqa: E402
from minha_casa.core.config import Settings  # noqa: E402
from minha_casa.core.db import MinhaCasaDB  # noqa: E402
from minha_casa.core.garden_schedule import (  # noqa: E402
    FLORIPA_12_MONTH_CALENDAR,
    PetSafeViolationError,
    WeatherSnapshot,
    build_saturday_digest_keyboard,
    build_saturday_garden_digest,
    describe_floripa_season,
    evaluate_pruning_alerts,
    evaluate_weather_guidance,
    format_12_month_calendar_summary,
    is_first_saturday_of_month,
    validate_pet_safe_garden_input,
)


class TestJardimEAvisos(unittest.TestCase):
    """Valida catálogo expandido, clima/sazonalidade Floripa, SQLite de cuidados/insumos e callbacks."""

    def test_sazonalidade_e_janela_poda_mirtilo_amora(self) -> None:
        """Confirma que julho/agosto dispara alerta de poda principal para Mirtilo e Pé de Amora."""
        winter = describe_floripa_season(7)
        self.assertIn("Janela de Poda Principal", winter["season"])
        pruning_jul = "\n".join(evaluate_pruning_alerts(7))
        self.assertIn("Mirtilo", pruning_jul)
        self.assertIn("Pé de Amora", pruning_jul)
        self.assertIn("canela em pó", pruning_jul)

        summer = describe_floripa_season(12)
        self.assertIn("Verão", summer["season"])
        pruning_dec = "\n".join(evaluate_pruning_alerts(12))
        self.assertIn("Julho/Agosto", pruning_dec)

    def test_orientacao_climatica_chuva_e_vento_sul(self) -> None:
        """Garante que chuva acumulada pula rega/alerta fungos e vento forte alerta proteção de vasos."""
        rainy_windy = WeatherSnapshot(rain_mm_window=42.5, max_wind_kmh=48.0)
        guidance = "\n".join(evaluate_weather_guidance(rainy_windy))
        self.assertIn("pule a rega externa", guidance)
        self.assertIn("drenagem", guidance)
        self.assertIn("Alerta de vento forte", guidance)

        digest = build_saturday_garden_digest(
            reference_date=datetime(2026, 7, 18, 10, 0),
            weather=rainy_windy,
            low_supplies=["Turfa de Sphagnum (Mirtilo pH 4,5-5,2)"],
        )
        self.assertIn("18/07/2026", digest)
        self.assertIn("pH 4,5–5,2", digest)
        self.assertIn("Turfa de Sphagnum", digest)
        self.assertTrue(len(build_saturday_digest_keyboard("20260718")) >= 2)

    def test_sqlite_diario_cuidados_e_insumos(self) -> None:
        """Valida criação do seed de insumos, alternância de estoque e registro de diário no SQLite."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = MinhaCasaDB(Path(tmp_dir) / "test.db")
            supplies = db.list_garden_supplies()
            self.assertGreaterEqual(len(supplies), 6)

            first = supplies[0]
            toggled = db.toggle_garden_supply(int(first["id"]))
            self.assertIsNotNone(toggled)
            self.assertNotEqual(toggled["status"], first["status"])

            log_id = db.log_garden_care(
                plant_name="Mirtilo",
                action_type="Transplante",
                status="done",
                notes="Vaso 50L com turfa + casca de pinus",
                chat_id=12345,
            )
            self.assertGreater(log_id, 0)
            logs = db.list_garden_care_logs(limit=5)
            self.assertEqual(logs[0]["plant_name"], "Mirtilo")

    def test_callbacks_jardim_e_insumos_seguem_regra_confirmacao_e_delecao(self) -> None:
        """Garante que botões garden:done, garden:snooze e supply:toggle confirmam e apagam o card original."""
        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_path = Path(tmp_dir)
                db = MinhaCasaDB(tmp_path / "test.db")
                db.register_chat(chat_id=777, username="tito")
                settings = Settings(
                    repo_root=REPO_ROOT,
                    bot_token="fake-token",
                    bot_username="cuidador_casa_bot",
                    allowed_chat_ids={777},
                    db_path=tmp_path / "test.db",
                    obsidian_vault=tmp_path / "vault",
                    agy_path="agy.exe",
                    agy_timeout=30,
                    agy_effort="medium",
                )
                bot_app = MinhaCasaBotApp(settings=settings, db=db)

                for cb_data in (
                    "garden:done:rotina-20261212",
                    "garden:snooze:rotina-20261212",
                    "supply:toggle:1",
                    "menu:calendar",
                ):
                    fake_bot = MagicMock()
                    fake_bot.send_message = AsyncMock()
                    query = MagicMock()
                    query.data = cb_data
                    query.answer = AsyncMock()
                    query.get_bot = MagicMock(return_value=fake_bot)
                    query.message = MagicMock()
                    query.message.chat_id = 777
                    query.message.message_thread_id = None
                    query.message.delete = AsyncMock()
                    query.message.get_bot = MagicMock(return_value=fake_bot)

                    update = MagicMock()
                    update.effective_chat = MagicMock(id=777)
                    update.effective_user = MagicMock(username="tito", first_name="Tito")
                    update.effective_message = query.message
                    update.callback_query = query

                    context = MagicMock()
                    context.bot = fake_bot

                    await bot_app.handle_callback(update, context)
                    query.message.delete.assert_awaited_once()
                    self.assertGreaterEqual(fake_bot.send_message.await_count, 1)

                logs = db.list_garden_care_logs(limit=5)
                statuses = {item["status"] for item in logs}
                self.assertIn("done", statuses)
                self.assertIn("snoozed", statuses)

        asyncio.run(_run())

    def test_html_e_contrato_contem_novas_plantas_indoor_e_lojas_floripa(self) -> None:
        """Confirma que a página HTML e data/casa_estado.json contêm todas as atualizações aprovadas."""
        html_text = (REPO_ROOT / "docs" / "plans" / "plano-horta-temperos-floripa.html").read_text(encoding="utf-8")
        for expected in (
            "Vaso de 7 Ervas",
            "Calêndula",
            "Pimenteira",
            "Citronela",
            "Cultivos Dentro de Casa",
            "Orquídea Phalaenopsis",
            "Flor-de-Cera",
            "Peperômia-Scandens",
            "Jiboia",
            "Mirtilo",
            "Pé de Amora",
            "Casa de Barro",
            "Usina da Argila",
            "Levilla Cerâmica",
            "Primavera Garden Center",
            "Junkes Garden Center",
            "SOS Planta",
            "Sábado às 10h",
            "Checklist de Sábado no Quintal",
            "Calendário 12 Meses",
            "Extras Opcionais — Fase 2",
            "hasBlockedPetSafeTerm",
            "Em Casa (16)",
            "Couve",
            "Peixinho-da-horta",
            "Ora-pro-nóbis",
            "Manjericão",
            "Orégano",
            "Boldo",
            "Pimenta Biquinho",
            "Abacaxi",
            "Campânula",
            "Maranta-cinza",
            "cochonilha-farinhenta",
            "site.webmanifest",
            "/sw.js",
            "favicon.svg",
            "triggerPwaInstall",
        ):
            self.assertIn(expected, html_text, f"Item ausente no HTML interativo: {expected}")

        state = json.loads((REPO_ROOT / "data" / "casa_estado.json").read_text(encoding="utf-8"))
        plant_map = {p["id"]: p for p in state.get("catalogo_plantas", [])}
        for required_id in (
            "sete-ervas",
            "calendula",
            "pimenteira",
            "citronela",
            "mirtilo",
            "amora",
            "orquidea-phalaenopsis",
            "peperomia-scandens",
            "jiboia",
            "couve",
            "peixinho-da-horta",
            "ora-pro-nobis",
            "manjericao",
            "oregano",
            "boldo",
            "pimenta-biquinho",
            "abacaxi",
            "campanula",
            "maranta-cinza",
        ):
            self.assertIn(required_id, plant_map)
        self.assertNotIn("melancia", plant_map)
        self.assertEqual(plant_map["maranta-cinza"]["status"], "em-casa-em-tratamento")
        self.assertTrue(plant_map["peixinho-da-horta"]["pet_safe"])
        self.assertFalse(plant_map["boldo"]["pet_safe"])
        self.assertFalse(plant_map["oregano"]["pet_safe"])
        self.assertFalse(plant_map["pimenta-biquinho"]["pet_safe"])
        self.assertIn("adubacao_pet_safe", plant_map["mirtilo"])
        self.assertIn("adubacao_pet_safe", plant_map["amora"])
        self.assertIn("solo", plant_map["mirtilo"])
        self.assertIn("sol", plant_map["amora"])

    def test_calendario_12_meses_floripa_completo(self) -> None:
        """Valida que os 12 meses de Florianópolis existem com orientações distintas de clima, poda e adubação."""
        self.assertEqual(set(FLORIPA_12_MONTH_CALENDAR.keys()), set(range(1, 13)))
        required_keys = (
            "month_name",
            "season",
            "focus",
            "climate_alert",
            "pruning_focus",
            "fertilizer_tip",
            "saturday_tip",
        )
        for month_num in range(1, 13):
            info = describe_floripa_season(month_num)
            for key in required_keys:
                self.assertTrue(info.get(key), f"Chave '{key}' vazia no mês {month_num}")

        self.assertIn("fungo", describe_floripa_season(1)["climate_alert"].lower())
        self.assertIn("vento sul", describe_floripa_season(5)["climate_alert"].lower())
        self.assertIn("mirtilo", describe_floripa_season(7)["pruning_focus"].lower())

        summary_text = format_12_month_calendar_summary(current_month=12)
        for month_name in ("Janeiro", "Julho", "Agosto", "Dezembro"):
            self.assertIn(month_name, summary_text)
        self.assertIn("👉 **Dezembro**", summary_text)

    def test_trava_programatica_pet_safe_bloqueia_torta_de_mamona(self) -> None:
        """Garante bloqueio real contra torta de mamona/ricina sem bloquear menções de proibição explícita."""
        for bad in (
            "Adubei o mirtilo com torta de mamona",
            "Comprar MAMONA no viveiro",
            "Adubo orgânico com Ricinus communis",
        ):
            with self.assertRaises(PetSafeViolationError):
                validate_pet_safe_garden_input(bad)

        # Frases com negação explícita ("sem mamona", "zero torta de mamona") permanecem permitidas
        validate_pet_safe_garden_input("Forth Bokashi (sem mamona)", "Zero torta de mamona")

        with tempfile.TemporaryDirectory() as tmp_dir:
            db = MinhaCasaDB(Path(tmp_dir) / "test.db")
            with self.assertRaises(PetSafeViolationError):
                db.log_garden_care(
                    plant_name="Amora",
                    action_type="Adubação",
                    notes="Usei torta de mamona na base",
                )
            with self.assertRaises(PetSafeViolationError):
                db.add_suggestion(
                    environment_id="jardim-quintal-varanda",
                    category="jardinagem",
                    title="Adubação reforçada",
                    summary="Aplicar torta de mamona nas frutíferas",
                    materials=[],
                )

    def test_primeiro_sabado_mensal_vs_sabado_curto_e_idempotencia(self) -> None:
        """Valida que o 1º sábado inclui Resumo Mensal, sábados seguintes ficam curtos e adiamento é lembrado."""
        first_sat = datetime(2026, 12, 5, 10, 0)
        regular_sat = datetime(2026, 12, 12, 10, 0)
        self.assertTrue(is_first_saturday_of_month(first_sat))
        self.assertFalse(is_first_saturday_of_month(regular_sat))

        weather = WeatherSnapshot(rain_mm_window=10.0, max_wind_kmh=20.0)
        monthly_digest = build_saturday_garden_digest(reference_date=first_sat, weather=weather)
        short_digest = build_saturday_garden_digest(
            reference_date=regular_sat,
            weather=weather,
            recent_care_logs=[
                {"plant_name": "rotina-20261205", "action_type": "Adiado 1 semana", "status": "snoozed"}
            ],
        )

        self.assertIn("1º Sábado do Mês", monthly_digest)
        self.assertIn("Resumo Mensal", monthly_digest)
        self.assertIn("Check Rápido do Jardim", short_digest)
        self.assertNotIn("Resumo Mensal", short_digest)
        self.assertIn("Adiado da semana passada", short_digest)
        self.assertGreater(len(monthly_digest), len(short_digest))

        with tempfile.TemporaryDirectory() as tmp_dir:
            db = MinhaCasaDB(Path(tmp_dir) / "test.db")
            self.assertFalse(db.has_garden_digest_run("20261212"))
            db.record_garden_digest_run("20261212", is_monthly=False)
            self.assertTrue(db.has_garden_digest_run("20261212"))


if __name__ == "__main__":
    unittest.main()
