"""Testes automatizados de arquitetura, contratos e sincronização Obsidian do projeto Minha Casa."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import sync_obsidian  # noqa: E402


class TestProjetoMinhaCasa(unittest.TestCase):
    """Valida estrutura de subagentes, contrato de dados e espelhamento no Obsidian."""

    def test_contrato_casa_estado_json_valido(self) -> None:
        """Verifica se data/casa_estado.json existe e contém as chaves obrigatórias do contrato."""
        state_file = REPO_ROOT / "data" / "casa_estado.json"
        self.assertTrue(state_file.exists(), "Arquivo data/casa_estado.json ausente.")

        data = json.loads(state_file.read_text(encoding="utf-8"))
        for required_key in (
            "schema_version",
            "projeto",
            "perfil_imovel",
            "ambientes",
            "projetos_reforma_decoracao",
            "catalogo_plantas",
            "orcamento",
        ):
            self.assertIn(required_key, data)

        self.assertEqual(
            data["projeto"]["pilares"],
            ["pequenas-reformas", "decoracao", "jardinagem"],
        )
        self.assertGreaterEqual(len(data["ambientes"]), 2)

    def test_regras_e_subagentes_obrigatorios_presentes(self) -> None:
        """Garante que a regra de orquestração e todos os 8 subagentes possuam SKILL.md válido."""
        rule_file = REPO_ROOT / ".agents" / "rules" / "subagent_orchestration.md"
        self.assertTrue(rule_file.exists(), "Regra subagent_orchestration.md ausente.")
        rule_text = rule_file.read_text(encoding="utf-8")
        self.assertIn("AGUARDANDO APROVAÇÃO", rule_text)
        self.assertIn("po-orchestrator", rule_text)

        expected_skills = [
            "po-orchestrator",
            "casa-jardim-research-radar",
            "sugestor-ambientes-materiais",
            "ux-ui-auditor",
            "solucionador-problemas-casa",
            "arquiteto-reformas-diy",
            "curador-decoracao-espacial",
            "paisagista-jardim-floripa",
            "pesquisador-precos-fornecedores",
            "qa-minha-casa",
        ]
        for skill in expected_skills:
            skill_md = REPO_ROOT / ".agents" / "skills" / skill / "SKILL.md"
            self.assertTrue(skill_md.exists(), f"Skill ausente: {skill}")
            content = skill_md.read_text(encoding="utf-8")
            self.assertIn(f"name: {skill}", content)
            self.assertIn("description:", content)

        self.assertTrue(
            (REPO_ROOT / ".agents" / "skills" / "casa-jardim-research-radar" / "weekly_prompt.md").exists()
        )
        self.assertTrue(
            (REPO_ROOT / ".agents" / "skills" / "sugestor-ambientes-materiais" / "scheduled_prompt.md").exists()
        )
        self.assertTrue(
            (REPO_ROOT / ".agents" / "skills" / "ux-ui-auditor" / "weekly_prompt.md").exists()
        )

    def test_sync_obsidian_em_diretorio_temporario_e_check(self) -> None:
        """Valida o espelhamento de subpastas mapeadas e a detecção de sincronia no modo check."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            docs_dir = tmp_path / "docs"
            vault_dir = tmp_path / "vault"
            (docs_dir / "pesquisas").mkdir(parents=True)
            (docs_dir / "plans").mkdir(parents=True)
            (docs_dir / "ambientes").mkdir(parents=True)

            (docs_dir / "00-INDEX.md").write_text("# Índice\n", encoding="utf-8")
            (docs_dir / "pesquisas" / "2026-12-11-teste.md").write_text(
                "## Camada 1\nResumo\n## Camada 2\nDetalhes\n", encoding="utf-8"
            )
            (docs_dir / "plans" / "2026-12-11-plano.md").write_text("# Plano\n", encoding="utf-8")
            (docs_dir / "ambientes" / "sala.md").write_text("# Sala\n", encoding="utf-8")

            report = sync_obsidian.sync_docs_to_obsidian(docs_dir, vault_dir, check_only=False)
            self.assertEqual(len(report["copied"]), 4)
            self.assertEqual(len(report["blocked_sensitive"]), 0)
            self.assertTrue((vault_dir / "02-Pesquisas" / "2026-12-11-teste.md").exists())
            self.assertTrue((vault_dir / "04-Planos-PO" / "2026-12-11-plano.md").exists())
            self.assertTrue((vault_dir / "06-Ambientes" / "sala.md").exists())

            check_report = sync_obsidian.sync_docs_to_obsidian(docs_dir, vault_dir, check_only=True)
            self.assertEqual(len(check_report["out_of_sync"]), 0)
            self.assertEqual(len(check_report["in_sync"]), 4)

    def test_sync_obsidian_bloqueia_dados_sensiveis(self) -> None:
        """Assegura que arquivos contendo tokens ou CPF não sejam copiados para o Obsidian."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            docs_dir = tmp_path / "docs"
            vault_dir = tmp_path / "vault"
            docs_dir.mkdir(parents=True)
            (docs_dir / "segredo.md").write_text(
                "Exemplo proibido: authz_token=abc123456 e CPF 123.456.789-00\n",
                encoding="utf-8",
            )

            report = sync_obsidian.sync_docs_to_obsidian(docs_dir, vault_dir, check_only=False)
            self.assertEqual(len(report["blocked_sensitive"]), 1)
            self.assertFalse((vault_dir / "segredo.md").exists())

    def test_vault_real_obsidian_sincronizado_e_registrado(self) -> None:
        """Confirma que o vault Minha-Casa real está sincronizado com docs/ e listado no MASTER-INDEX."""
        vault_dir = sync_obsidian.DEFAULT_OBSIDIAN_VAULT
        self.assertTrue(vault_dir.exists(), "Vault Obsidian Minha-Casa não encontrado.")

        exit_code = sync_obsidian.main(["--check", "--docs-dir", str(REPO_ROOT / "docs"), "--vault-dir", str(vault_dir)])
        self.assertEqual(exit_code, 0, "Vault Obsidian Minha-Casa fora de sincronia com docs/.")

        master_index = vault_dir.parent / "00-MASTER-INDEX.md"
        self.assertTrue(master_index.exists())
        master_text = master_index.read_text(encoding="utf-8")
        self.assertIn("Minha-Casa\\00-INDEX.md", master_text)


if __name__ == "__main__":
    unittest.main()
