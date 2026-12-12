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
    WeatherSnapshot,
    build_saturday_digest_keyboard,
    build_saturday_garden_digest,
    describe_floripa_season,
    evaluate_pruning_alerts,
    evaluate_weather_guidance,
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

                for cb_data in ("garden:done:rotina-20261212", "garden:snooze:rotina-20261212", "supply:toggle:1"):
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
        ):
            self.assertIn(expected, html_text, f"Item ausente no HTML interativo: {expected}")

        state = json.loads((REPO_ROOT / "data" / "casa_estado.json").read_text(encoding="utf-8"))
        plant_ids = {p["id"] for p in state.get("catalogo_plantas", [])}
        for required_id in ("sete-ervas", "calendula", "pimenteira", "citronela", "mirtilo", "amora", "orquidea-phalaenopsis", "peperomia-scandens", "jiboia"):
            self.assertIn(required_id, plant_ids)


if __name__ == "__main__":
    unittest.main()
