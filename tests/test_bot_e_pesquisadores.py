"""Testes automatizados do Bot Telegram, helper de callbacks anti-poluição, SQLite e roteador de agentes."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from minha_casa.bot.health_server import BotHealthServer  # noqa: E402
from minha_casa.bot.telegram_bot import MinhaCasaBotApp, split_telegram_message  # noqa: E402
from minha_casa.bot.telegram_callbacks import confirm_and_delete_callback_message  # noqa: E402
from minha_casa.bot.telegram_format import (  # noqa: E402
    markdown_to_telegram_html,
    split_and_format_telegram_html,
    strip_markdown_plain,
)
from minha_casa.core.agent_bridge import build_solution_prompt, route_specialist_for_message  # noqa: E402
from minha_casa.core.cli_suggestions import (  # noqa: E402
    format_suggestion_card_text,
    import_suggestions_from_file,
)
from minha_casa.core.config import Settings  # noqa: E402
from minha_casa.core.db import MinhaCasaDB  # noqa: E402


class TestBotEPesquisadores(unittest.TestCase):
    """Valida persistência SQLite, roteamento de pesquisadores e regra global de callbacks Telegram."""

    def test_sqlite_chats_problemas_e_sugestoes_materiais_reais(self) -> None:
        """Garante cadastro de chat principal, ciclo de vida de problemas e deduplicação de sugestões."""
        with tempfile.TemporaryDirectory() as tmp:
            db = MinhaCasaDB(Path(tmp) / "minha_casa.db")

            first = db.register_chat(chat_id=1001, username="tito", thread_id=55)
            self.assertEqual(first["is_primary"], 1)
            self.assertTrue(db.is_chat_authorized(1001, set()))
            self.assertFalse(db.is_chat_authorized(9999, set()))

            db.set_active_environment(1001, "banheiro")
            self.assertEqual(db.get_active_environment(1001), "banheiro")

            prob_id = db.create_problem(
                chat_id=1001,
                environment_id="banheiro",
                title="Mofo no teto acima do box",
                description="Teto acumulando mofo após banhos quentes.",
            )
            db.update_problem_solution(
                problem_id=prob_id,
                solution_summary="Limpeza com água sanitária diluída + Suvinil Anti-Mofo.",
                materials=[{"nome": "Suvinil Anti-Mofo", "preco_estimado_brl": 180}],
                status="solving",
            )
            problem = db.get_problem(prob_id)
            self.assertIsNotNone(problem)
            self.assertEqual(problem["status"], "solving")
            self.assertEqual(len(problem["materials"]), 1)

            sample_json = Path(tmp) / "sugestoes.json"
            sample_json.write_text(
                json.dumps(
                    [
                        {
                            "environment_id": "jardim-quintal-varanda",
                            "category": "jardinagem",
                            "title": "Horta vertical pet-safe com alecrim e manjericão",
                            "summary": "Painel de madeira tratada + vasos autoirrigáveis seguros para cães.",
                            "materials": [
                                {
                                    "nome": "Vaso autoirrigável Raiz N03",
                                    "especificacao": "Polipropileno UV",
                                    "preco_estimado_brl": 35,
                                    "onde_comprar": "Viveiro / Leroy Merlin",
                                }
                            ],
                            "estimated_min_brl": 250,
                            "estimated_max_brl": 450,
                            "pet_safe": True,
                        }
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            first_import = import_suggestions_from_file(db, sample_json)
            second_import = import_suggestions_from_file(db, sample_json)
            self.assertEqual(first_import, {"inserted": 1, "skipped": 0})
            self.assertEqual(second_import, {"inserted": 0, "skipped": 1})

            pending = db.list_suggestions(status="pending", only_unnotified=True)
            self.assertEqual(len(pending), 1)
            card = format_suggestion_card_text(pending[0])
            self.assertIn("100% Pet-Safe", card)
            self.assertIn("Vaso autoirrigável Raiz N03", card)

            db.update_suggestion_status(pending[0]["id"], "approved", "Aprovada!")
            ctx = db.export_agent_context()
            self.assertEqual(len(ctx["approved_suggestions"]), 1)
            self.assertEqual(len(ctx["solving_problems"]), 1)

    def test_roteador_de_pesquisadores_e_prompt_materiais_reais(self) -> None:
        """Verifica se cada tipo de mensagem aciona o subagente pesquisador correto com trava pet-safe."""
        self.assertEqual(
            route_specialist_for_message("A parede do muro está com infiltração e mofo"),
            "solucionador-problemas-casa",
        )
        self.assertEqual(
            route_specialist_for_message("Quais plantas resistentes ao vento posso colocar no vaso?"),
            "paisagista-jardim-floripa",
        )
        self.assertEqual(
            route_specialist_for_message("Onde comprar luminária externa e quanto custa?"),
            "pesquisador-precos-fornecedores",
        )
        self.assertEqual(
            route_specialist_for_message("Qual paleta de cor e iluminação combina com a sala?"),
            "curador-decoracao-espacial",
        )
        self.assertEqual(
            route_specialist_for_message("Quero fazer uma pintura no muro externo"),
            "arquiteto-reformas-diy",
        )

        settings = Settings(
            repo_root=REPO_ROOT,
            bot_token="dummy",
            bot_username="test_bot",
            allowed_chat_ids=set(),
            db_path=REPO_ROOT / "data" / "test.db",
            obsidian_vault=REPO_ROOT / "docs",
            agy_path=Path("agy.exe"),
            agy_timeout="5m",
            agy_effort="medium",
        )
        prompt = build_solution_prompt(
            settings=settings,
            agent_name="solucionador-problemas-casa",
            user_message="Mofo perto do rodapé do quintal",
            environment_id="jardim-quintal-varanda",
        )
        self.assertIn("MATERIAIS REAIS", prompt)
        self.assertIn("PET-SAFE", prompt)
        self.assertIn("torta de mamona", prompt)
        self.assertIn("FLUXO DE CONVERSA NATURAL", prompt)
        self.assertIn("NUNCA mencione nomes internos de subagentes", prompt)

    def test_dispatch_research_nao_anuncia_subagente_e_usa_typing(self) -> None:
        """Confirma que a resposta no chat vem direta sem aviso de qual subagente foi invocado."""
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(
                repo_root=REPO_ROOT,
                bot_token="dummy",
                bot_username="cuidador_casa_bot",
                allowed_chat_ids=set(),
                db_path=Path(tmp) / "minha_casa.db",
                obsidian_vault=REPO_ROOT / "docs",
                agy_path=Path("agy.exe"),
                agy_timeout="5m",
                agy_effort="medium",
            )
            db = MinhaCasaDB(settings.db_path)
            app_ctrl = MinhaCasaBotApp(settings=settings, db=db)
            fake_bot = SimpleNamespace(
                send_message=AsyncMock(),
                send_chat_action=AsyncMock(),
            )

            with patch(
                "minha_casa.bot.telegram_bot.run_agent_async",
                new=AsyncMock(return_value="Oi! Para essa área, vale usar **húmus de minhoca**."),
            ):
                asyncio.run(
                    app_ctrl._dispatch_research_task(
                        bot=fake_bot,
                        chat_id=1001,
                        thread_id=None,
                        agent_name="paisagista-jardim-floripa",
                        user_message="Qual adubo seguro posso usar?",
                        environment_id="jardim-quintal-varanda",
                    )
                )

            fake_bot.send_chat_action.assert_awaited()
            self.assertEqual(fake_bot.send_message.await_count, 1)
            sent_text = fake_bot.send_message.await_args_list[0].kwargs["text"]
            self.assertNotIn("Acionei", sent_text)
            self.assertNotIn("paisagista-jardim-floripa", sent_text)
            self.assertIn("<b>húmus de minhoca</b>", sent_text)

    def test_callback_helper_confirma_preserva_thread_e_apaga_card(self) -> None:
        """Garante conformidade com a Regra Global: confirmar em thread + apagar card + enviar próximo passo."""
        fake_bot = SimpleNamespace(send_message=AsyncMock())
        fake_message = SimpleNamespace(
            chat_id=12345,
            message_thread_id=77,
            delete=AsyncMock(),
            get_bot=lambda: fake_bot,
        )
        fake_query = SimpleNamespace(
            answer=AsyncMock(),
            message=fake_message,
            get_bot=lambda: fake_bot,
            edit_message_reply_markup=AsyncMock(),
        )

        outcome = asyncio.run(
            confirm_and_delete_callback_message(
                query=fake_query,
                confirmation_text="✅ Sugestão aprovada!",
                follow_up_text="Escolha o próximo passo:",
                follow_up_markup="FAKE_MARKUP",
            )
        )

        self.assertTrue(outcome["confirmed"])
        self.assertTrue(outcome["deleted"])
        self.assertFalse(outcome["fallback_markup_cleared"])
        self.assertTrue(outcome["follow_up_sent"])

        self.assertEqual(fake_bot.send_message.await_count, 2)
        first_call_kwargs = fake_bot.send_message.await_args_list[0].kwargs
        self.assertEqual(first_call_kwargs["chat_id"], 12345)
        self.assertEqual(first_call_kwargs["message_thread_id"], 77)
        self.assertEqual(first_call_kwargs["text"], "✅ Sugestão aprovada!")
        fake_message.delete.assert_awaited_once()
        fake_query.edit_message_reply_markup.assert_not_awaited()

    def test_callback_helper_fallback_remove_reply_markup_quando_delecao_falha(self) -> None:
        """Valida fallback seguro removendo reply_markup se o Telegram recusar deleção (>48h)."""
        fake_bot = SimpleNamespace(send_message=AsyncMock())
        fake_message = SimpleNamespace(
            chat_id=12345,
            message_thread_id=None,
            delete=AsyncMock(side_effect=RuntimeError("Message can't be deleted")),
            get_bot=lambda: fake_bot,
        )
        fake_query = SimpleNamespace(
            answer=AsyncMock(),
            message=fake_message,
            get_bot=lambda: fake_bot,
            edit_message_reply_markup=AsyncMock(),
        )

        outcome = asyncio.run(
            confirm_and_delete_callback_message(
                query=fake_query,
                confirmation_text="❌ Sugestão descartada.",
            )
        )

        self.assertTrue(outcome["confirmed"])
        self.assertFalse(outcome["deleted"])
        self.assertTrue(outcome["fallback_markup_cleared"])
        fake_query.edit_message_reply_markup.assert_awaited_once_with(reply_markup=None)

    def test_split_telegram_message_respeita_limite(self) -> None:
        """Verifica se respostas longas são divididas em blocos abaixo do limite do Telegram."""
        long_text = "\n".join(f"Linha {i} com especificação de material real." for i in range(200))
        chunks = split_telegram_message(long_text, limit=500)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 500)

    def test_markdown_para_telegram_html_completo_e_seguro(self) -> None:
        """Valida conversão de títulos, negrito, itálico, código, links, tabelas e escape HTML."""
        sample_md = (
            "### Solução para Umidade\n"
            "Use **Suvinil Proteção Total** com *acabamento fosco* e `IP65`.\n"
            "- Item com <tag> & símbolo\n"
            "> Atenção: manter cães afastados durante a secagem.\n"
            "[Leroy Merlin](https://www.leroymerlin.com.br)\n\n"
            "| Material | Preço |\n"
            "| --- | --- |\n"
            "| Vedacit Vedatop | R$ 95 |\n"
        )
        rendered = markdown_to_telegram_html(sample_md)
        self.assertIn("<b>Solução para Umidade</b>", rendered)
        self.assertIn("<b>Suvinil Proteção Total</b>", rendered)
        self.assertIn("<i>acabamento fosco</i>", rendered)
        self.assertIn("<code>IP65</code>", rendered)
        self.assertIn("• Item com &lt;tag&gt; &amp; símbolo", rendered)
        self.assertIn("<blockquote>Atenção: manter cães afastados durante a secagem.</blockquote>", rendered)
        self.assertIn('<a href="https://www.leroymerlin.com.br">Leroy Merlin</a>', rendered)
        self.assertIn("• <b>Material:</b> Vedacit Vedatop · <b>Preço:</b> R$ 95", rendered)
        self.assertNotIn("**", rendered)

        plain = strip_markdown_plain(sample_md)
        self.assertNotIn("**", plain)
        self.assertNotIn("###", plain)

        chunks = split_and_format_telegram_html(sample_md * 30, max_raw_chunk=600)
        self.assertGreater(len(chunks), 1)
        for html_chunk, plain_chunk in chunks:
            self.assertTrue(html_chunk)
            self.assertTrue(plain_chunk)

    def test_callback_helper_envia_em_html_e_faz_fallback_se_parse_falhar(self) -> None:
        """Confirma que o helper de callback envia parse_mode=HTML e cai para texto puro se falhar."""
        calls = []

        async def flaky_send(**kwargs):
            calls.append(kwargs)
            if kwargs.get("parse_mode") == "HTML" and len(calls) == 1:
                raise RuntimeError("BadRequest: Can't parse entities")

        fake_bot = SimpleNamespace(send_message=AsyncMock(side_effect=flaky_send))
        fake_message = SimpleNamespace(
            chat_id=12345,
            message_thread_id=None,
            delete=AsyncMock(),
            get_bot=lambda: fake_bot,
        )
        fake_query = SimpleNamespace(
            answer=AsyncMock(),
            message=fake_message,
            get_bot=lambda: fake_bot,
            edit_message_reply_markup=AsyncMock(),
        )

        outcome = asyncio.run(
            confirm_and_delete_callback_message(
                query=fake_query,
                confirmation_text="✅ **Aprovado** para `jardim`!",
            )
        )
        self.assertTrue(outcome["confirmed"])
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["parse_mode"], "HTML")
        self.assertIn("<b>Aprovado</b>", calls[0]["text"])
        self.assertNotIn("parse_mode", calls[1])
        self.assertEqual(calls[1]["text"], "✅ Aprovado para jardim!")

    def test_health_server_responde_ok_e_404(self) -> None:
        """Valida que o servidor loopback /health responde 200 OK para o Farol e 404 em rotas desconhecidas."""
        import urllib.error
        import urllib.request

        server = BotHealthServer(bot_username="cuidador_casa_bot", port=0)
        port = server.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["status"], "ok")
                self.assertEqual(payload["service"], "minha-casa-bot")
                self.assertEqual(payload["bot_username"], "cuidador_casa_bot")

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/nao-existe", timeout=3)
            self.assertEqual(ctx.exception.code, 404)
        finally:
            server.stop()


if __name__ == "__main__":
    unittest.main()
