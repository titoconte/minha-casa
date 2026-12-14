"""Testes automatizados para configuração da Vercel, gerador de portal estático e privacidade de public/."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_public_portal  # noqa: E402
import generate_pwa_assets  # noqa: E402


class TestPortalVercel(unittest.TestCase):
    """Valida deploy estático da Vercel, sincronia de planos HTML e isolamento de arquivos privados."""

    def test_vercel_json_configura_output_estatico_e_headers(self) -> None:
        """Confirma que vercel.json publica somente public/ sem build Python e com noindex."""
        vercel_file = REPO_ROOT / "vercel.json"
        self.assertTrue(vercel_file.exists(), "Arquivo vercel.json ausente na raiz.")

        config = json.loads(vercel_file.read_text(encoding="utf-8"))
        self.assertIsNone(config.get("framework"))
        self.assertEqual(config.get("buildCommand"), "")
        self.assertEqual(config.get("outputDirectory"), "public")
        self.assertTrue(config.get("cleanUrls"))

        headers_entries = config.get("headers", [])
        self.assertTrue(headers_entries, "Bloco headers ausente no vercel.json.")
        header_map = {
            item["key"]: item["value"]
            for block in headers_entries
            for item in block.get("headers", [])
        }
        self.assertEqual(header_map.get("X-Robots-Tag"), "noindex, nofollow")
        self.assertEqual(header_map.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(header_map.get("Service-Worker-Allowed"), "/")
        self.assertIn("application/manifest+json", header_map.get("Content-Type", ""))

    def test_build_public_portal_gera_indice_e_detecta_drift(self) -> None:
        """Testa geração de public/index.html, cópia de planos, limpeza de órfãos e modo --check."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            plans_dir = tmp_path / "docs" / "plans"
            public_dir = tmp_path / "public"
            plans_dir.mkdir(parents=True)

            sample_html = """<!DOCTYPE html>
<html lang="pt-BR">
<head><title>Plano Teste</title></head>
<body>
  <header class="hero">
    <span class="hero-badge">📍 Floripa</span>
    <h1>Reforma da Varanda</h1>
    <p>Resumo prático da reforma da varanda.</p>
  </header>
</body>
</html>
"""
            (plans_dir / "plano-varanda.html").write_text(sample_html, encoding="utf-8")

            report = build_public_portal.build_public_portal(plans_dir, public_dir, check_only=False)
            self.assertEqual(len(report["blocked_sensitive"]), 0)
            self.assertEqual(len(report["copied"]), 4)
            self.assertTrue((public_dir / "index.html").exists())
            self.assertTrue((public_dir / "site.webmanifest").exists())
            self.assertTrue((public_dir / "sw.js").exists())
            self.assertTrue((public_dir / "planos" / "plano-varanda.html").exists())

            index_html = (public_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("Reforma da Varanda", index_html)
            self.assertIn("planos/plano-varanda.html", index_html)
            self.assertIn("📍 Floripa", index_html)
            self.assertIn("/site.webmanifest", index_html)
            self.assertIn("/sw.js", index_html)
            self.assertIn("/favicon.svg", index_html)

            check_ok = build_public_portal.build_public_portal(plans_dir, public_dir, check_only=True)
            self.assertEqual(check_ok["out_of_sync"], [])

            # Simula arquivo órfão deixado em public/planos/
            orphan = public_dir / "planos" / "antigo.html"
            orphan.write_text("<html></html>", encoding="utf-8")
            check_drift = build_public_portal.build_public_portal(plans_dir, public_dir, check_only=True)
            self.assertIn(str(orphan), check_drift["out_of_sync"])

            clean_report = build_public_portal.build_public_portal(plans_dir, public_dir, check_only=False)
            self.assertIn(str(orphan), clean_report["removed"])
            self.assertFalse(orphan.exists())

    def test_build_public_portal_bloqueia_conteudo_sensivel(self) -> None:
        """Garante que um HTML com token ou CPF seja bloqueado antes de copiar para public/."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            plans_dir = tmp_path / "docs" / "plans"
            public_dir = tmp_path / "public"
            plans_dir.mkdir(parents=True)
            (plans_dir / "vazamento.html").write_text(
                "<html><body>Bearer secret_token_123 CPF 123.456.789-00</body></html>",
                encoding="utf-8",
            )

            exit_code = build_public_portal.main(
                ["--plans-dir", str(plans_dir), "--public-dir", str(public_dir)]
            )
            self.assertEqual(exit_code, 2)
            self.assertFalse((public_dir / "planos" / "vazamento.html").exists())

    def test_portal_real_sincronizado_e_sem_arquivos_privados(self) -> None:
        """Valida que public/ real está em dia com docs/plans/ e não expõe dados privados."""
        public_dir = REPO_ROOT / "public"
        self.assertTrue((public_dir / "index.html").exists())
        self.assertTrue((public_dir / "planos" / "plano-horta-temperos-floripa.html").exists())

        exit_code = build_public_portal.main(
            [
                "--check",
                "--plans-dir",
                str(REPO_ROOT / "docs" / "plans"),
                "--public-dir",
                str(public_dir),
            ]
        )
        self.assertEqual(exit_code, 0, "Pasta public/ fora de sincronia com docs/plans/*.html.")

        forbidden_suffixes = {".env", ".db", ".sqlite", ".jpg", ".jpeg", ".json"}
        allowed_root_pwa = set(build_public_portal.ALLOWED_PUBLIC_PWA_FILES)
        for published_file in public_dir.rglob("*"):
            if published_file.is_file():
                rel = published_file.relative_to(public_dir)
                self.assertNotIn(
                    published_file.suffix.lower(),
                    forbidden_suffixes,
                    f"Arquivo privado/inesperado encontrado em public/: {published_file}",
                )
                if published_file.suffix.lower() != ".html":
                    self.assertEqual(
                        len(rel.parts),
                        1,
                        f"Arquivo não-HTML fora da raiz pública: {rel}",
                    )
                    self.assertIn(
                        rel.name,
                        allowed_root_pwa,
                        f"Arquivo não autorizado na allowlist PWA de public/: {rel.name}",
                    )

    def test_pwa_manifest_service_worker_e_icones_validos(self) -> None:
        """Valida manifest PWA, Service Worker offline, dimensões dos ícones e geração determinística."""
        public_dir = REPO_ROOT / "public"
        manifest_path = public_dir / "site.webmanifest"
        sw_path = public_dir / "sw.js"
        self.assertTrue(manifest_path.exists(), "site.webmanifest ausente em public/.")
        self.assertTrue(sw_path.exists(), "sw.js ausente em public/.")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("display"), "standalone")
        self.assertEqual(manifest.get("start_url"), "/")
        self.assertEqual(manifest.get("short_name"), "Minha Casa")
        self.assertEqual(manifest.get("theme_color"), "#1f4b38")
        icon_specs = {(i["sizes"], i.get("purpose")) for i in manifest.get("icons", [])}
        self.assertIn(("192x192", "any"), icon_specs)
        self.assertIn(("192x192", "maskable"), icon_specs)
        self.assertIn(("512x512", "any"), icon_specs)
        self.assertIn(("512x512", "maskable"), icon_specs)
        self.assertTrue(manifest.get("shortcuts"), "Shortcuts ausentes no site.webmanifest.")

        sw_text = sw_path.read_text(encoding="utf-8")
        self.assertIn("plano-horta-temperos-floripa.html", sw_text)
        self.assertIn("self.addEventListener(\"fetch\"", sw_text)

        # Valida SVG e dimensões reais de todos os ícones raster publicados
        svg_text = (public_dir / "favicon.svg").read_text(encoding="utf-8")
        self.assertIn("<svg", svg_text)
        self.assertIn("#1a4030", svg_text)

        expected_dims = {
            "favicon-96x96.png": (96, 96),
            "apple-touch-icon.png": (180, 180),
            "web-app-manifest-192x192.png": (192, 192),
            "web-app-manifest-512x512.png": (512, 512),
        }
        for filename, dims in expected_dims.items():
            icon_path = public_dir / filename
            self.assertTrue(icon_path.exists(), f"Ícone PWA ausente: {filename}")
            with Image.open(icon_path) as img:
                self.assertEqual(img.size, dims, f"Dimensão inesperada em {filename}: {img.size}")

        with Image.open(public_dir / "favicon.ico") as ico_img:
            self.assertEqual(ico_img.format, "ICO")

        # Testa o gerador de ícones em diretório temporário
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            generated = generate_pwa_assets.generate_pwa_assets(
                tmp_path / "public", tmp_path / "brand"
            )
            self.assertEqual(len(generated), 6)
            self.assertTrue((tmp_path / "brand" / "favicon.svg").exists())


if __name__ == "__main__":
    unittest.main()
