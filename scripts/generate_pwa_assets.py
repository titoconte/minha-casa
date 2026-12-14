"""Gerador determinístico do favicon vetorial (SVG) e do pacote completo de ícones PWA do projeto Minha Casa."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw

# Paleta oficial do portal Minha Casa (verde-floresta, terracota, creme quente e folha fresca)
COLOR_BG_TOP = (26, 64, 48, 255)      # #1a4030
COLOR_BG_BOTTOM = (43, 98, 73, 255)   # #2b6249
COLOR_TERRACOTTA = (200, 109, 69, 255)  # #c86d45
COLOR_TERRACOTTA_HI = (222, 132, 91, 255)  # #de845b
COLOR_CREAM = (246, 244, 238, 255)    # #f6f4ee
COLOR_LEAF_DARK = (31, 75, 56, 255)   # #1f4b38
COLOR_LEAF_LIGHT = (114, 198, 146, 255)  # #72c692
COLOR_RING = (255, 255, 255, 36)

# Lista canônica de arquivos de ícone gerados em public/ (usada também pela trava de privacidade)
GENERATED_ICON_FILES: Tuple[str, ...] = (
    "favicon.svg",
    "favicon.ico",
    "favicon-96x96.png",
    "apple-touch-icon.png",
    "web-app-manifest-192x192.png",
    "web-app-manifest-512x512.png",
)


def resolve_repo_root() -> Path:
    """Resolve o diretório raiz do repositório a partir da localização deste script."""
    return Path(__file__).resolve().parent.parent


def build_favicon_svg() -> str:
    """Retorna o SVG vetorial oficial do ícone Minha Casa (casa + folha botânica em verde e terracota)."""
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Minha Casa">
  <defs>
    <linearGradient id="mc-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1a4030"/>
      <stop offset="100%" stop-color="#2b6249"/>
    </linearGradient>
    <linearGradient id="mc-roof" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#de845b"/>
      <stop offset="100%" stop-color="#c86d45"/>
    </linearGradient>
    <linearGradient id="mc-leaf" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#72c692"/>
      <stop offset="100%" stop-color="#2b6249"/>
    </linearGradient>
  </defs>
  <!-- Base arredondada verde-floresta -->
  <rect x="0" y="0" width="512" height="512" rx="112" fill="url(#mc-bg)"/>
  <!-- Corpo acolhedor da casa em creme quente -->
  <path d="M136 244 L256 146 L376 244 L376 376 C376 392 363 404 348 404 L164 404 C149 404 136 392 136 376 Z" fill="#f6f4ee"/>
  <!-- Telhado em terracota com chaminé discreta -->
  <rect x="318" y="138" width="32" height="62" rx="10" fill="#c86d45"/>
  <path d="M98 248 L244 126 C251 120 261 120 268 126 L414 248 C422 255 422 268 415 276 C408 284 396 285 388 278 L256 168 L124 278 C116 285 104 284 97 276 C90 268 90 255 98 248 Z" fill="url(#mc-roof)"/>
  <!-- Folha botânica no centro representando o jardim pet-safe -->
  <path d="M256 226 C298 242 320 282 310 326 C301 364 268 378 256 378 C244 378 211 364 202 326 C192 282 214 242 256 226 Z" fill="url(#mc-leaf)"/>
  <path d="M256 248 L256 368" stroke="#f6f4ee" stroke-width="9" stroke-linecap="round"/>
  <path d="M256 294 L286 274 M256 328 L226 306" stroke="#f6f4ee" stroke-width="8" stroke-linecap="round"/>
</svg>
"""


def _lerp_color(
    c1: Tuple[int, int, int, int],
    c2: Tuple[int, int, int, int],
    t: float,
) -> Tuple[int, int, int, int]:
    """Interpola linearmente duas cores RGBA dado um fator t entre 0 e 1."""
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))  # type: ignore[return-value]


def _draw_rounded_gradient(size: int, corner_radius: int) -> Image.Image:
    """Desenha um fundo com gradiente diagonal verde-floresta opcionalmente com cantos arredondados."""
    bg = Image.new("RGBA", (size, size), COLOR_BG_TOP)
    pixels = bg.load()
    denom = max(1, (size - 1) * 2)
    for y in range(size):
        for x in range(size):
            t = (x + y) / denom
            pixels[x, y] = _lerp_color(COLOR_BG_TOP, COLOR_BG_BOTTOM, t)

    if corner_radius <= 0:
        return bg

    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=corner_radius, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    return out


def _leaf_polygon(cx: float, top_y: float, bottom_y: float, half_w: float, steps: int = 36) -> List[Tuple[float, float]]:
    """Calcula um polígono suave em formato de folha botânica centrada em cx."""
    pts: List[Tuple[float, float]] = []
    height = bottom_y - top_y
    # Lado direito (do topo para a base)
    for i in range(steps + 1):
        u = i / steps
        y = top_y + height * u
        width = half_w * math.sin(math.pi * (u ** 0.82))
        pts.append((cx + width, y))
    # Lado esquerdo (da base de volta para o topo)
    for i in range(steps, -1, -1):
        u = i / steps
        y = top_y + height * u
        width = half_w * math.sin(math.pi * (u ** 0.82))
        pts.append((cx - width, y))
    return pts


def render_master_icon(size: int = 1024, maskable_full_bleed: bool = False) -> Image.Image:
    """Renderiza a arte mestre em alta resolução usando Pillow para posterior redução com anti-aliasing."""
    radius = 0 if maskable_full_bleed else int(size * 0.22)
    img = _draw_rounded_gradient(size, corner_radius=radius)
    draw = ImageDraw.Draw(img, "RGBA")

    # Escala otimizada: full-bleed respeita safe-zone 80% do Android; favicon maximiza legibilidade em 16x16
    scale = 0.88 if maskable_full_bleed else 1.04
    offset = size * (1.0 - scale) / 2.0

    def sx(v: float) -> float:
        """Mapeia coordenada horizontal do viewBox 512 para o canvas atual."""
        return offset + (v / 512.0) * size * scale

    def sy(v: float) -> float:
        """Mapeia coordenada vertical do viewBox 512 para o canvas atual."""
        return offset + (v / 512.0) * size * scale

    # Chaminé em terracota
    draw.rounded_rectangle(
        (sx(318), sy(138), sx(350), sy(210)),
        radius=int(size * 0.018),
        fill=COLOR_TERRACOTTA,
    )

    # Corpo da casa em creme quente (base retangular arredondada + triângulo superior)
    draw.polygon(
        [(sx(136), sy(246)), (sx(256), sy(148)), (sx(376), sy(246)), (sx(376), sy(370)), (sx(136), sy(370))],
        fill=COLOR_CREAM,
    )
    draw.rounded_rectangle(
        (sx(136), sy(246), sx(376), sy(404)),
        radius=int(size * 0.045),
        fill=COLOR_CREAM,
    )

    # Telhado em terracota com espessura arredondada nas pontas
    roof_w = max(8, int(size * 0.068 * scale))
    roof_pts = [(sx(108), sy(262)), (sx(256), sy(138)), (sx(404), sy(262))]
    draw.line(roof_pts, fill=COLOR_TERRACOTTA, width=roof_w, joint="curve")
    cap_r = roof_w / 2.0
    for px, py in roof_pts:
        draw.ellipse((px - cap_r, py - cap_r, px + cap_r, py + cap_r), fill=COLOR_TERRACOTTA)

    # Filete de luz sutil no topo do telhado
    hi_w = max(3, int(roof_w * 0.28))
    draw.line(
        [(sx(118), sy(248)), (sx(256), sy(132)), (sx(394), sy(248))],
        fill=COLOR_TERRACOTTA_HI,
        width=hi_w,
        joint="curve",
    )

    # Folha botânica central (metade esquerda verde-floresta, metade direita verde-claro fresco)
    full_leaf = _leaf_polygon(sx(256), sy(224), sy(378), half_w=(58.0 / 512.0) * size * scale)
    draw.polygon(full_leaf, fill=COLOR_LEAF_DARK)

    right_leaf = [(sx(256), sy(224))] + [pt for pt in full_leaf if pt[0] >= sx(256)] + [(sx(256), sy(378))]
    draw.polygon(right_leaf, fill=COLOR_LEAF_LIGHT)

    # Nervura central e duas nervuras laterais em creme
    vein_w = max(3, int(size * 0.017 * scale))
    draw.line([(sx(256), sy(248)), (sx(256), sy(368))], fill=COLOR_CREAM, width=vein_w)
    side_w = max(2, int(size * 0.014 * scale))
    draw.line([(sx(256), sy(296)), (sx(286), sy(274))], fill=COLOR_CREAM, width=side_w)
    draw.line([(sx(256), sy(328)), (sx(226), sy(306))], fill=COLOR_CREAM, width=side_w)

    return img


def generate_pwa_assets(public_dir: Path, brand_dir: Path | None = None) -> List[Path]:
    """Gera o SVG fonte e todos os arquivos de favicon e ícones PWA no diretório público informado."""
    public_dir.mkdir(parents=True, exist_ok=True)
    generated: List[Path] = []

    svg_content = build_favicon_svg()
    svg_public = public_dir / "favicon.svg"
    svg_public.write_text(svg_content, encoding="utf-8", newline="\n")
    generated.append(svg_public)

    if brand_dir is not None:
        brand_dir.mkdir(parents=True, exist_ok=True)
        (brand_dir / "favicon.svg").write_text(svg_content, encoding="utf-8", newline="\n")

    # Renderiza duas matrizes mestres: arredondada (favicon/browser) e full-bleed (Apple Touch & PWA maskable)
    master_rounded = render_master_icon(size=1024, maskable_full_bleed=False)
    master_full = render_master_icon(size=1024, maskable_full_bleed=True)

    # favicon.ico multi-resolução (16x16, 32x32, 48x48)
    ico_path = public_dir / "favicon.ico"
    master_rounded.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    generated.append(ico_path)

    # favicon-96x96.png (com cantos arredondados transparentes)
    png_96 = public_dir / "favicon-96x96.png"
    master_rounded.resize((96, 96), Image.Resampling.LANCZOS).save(png_96, format="PNG", optimize=True)
    generated.append(png_96)

    # apple-touch-icon.png (180x180 opaco — iOS aplica sua própria máscara squircle)
    apple_path = public_dir / "apple-touch-icon.png"
    master_full.convert("RGB").resize((180, 180), Image.Resampling.LANCZOS).save(
        apple_path, format="PNG", optimize=True
    )
    generated.append(apple_path)

    # web-app-manifest-192x192.png e 512x512.png (full-bleed safe-zone para Android maskable + any)
    for dim in (192, 512):
        out_path = public_dir / f"web-app-manifest-{dim}x{dim}.png"
        master_full.convert("RGB").resize((dim, dim), Image.Resampling.LANCZOS).save(
            out_path, format="PNG", optimize=True
        )
        generated.append(out_path)

    return generated


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Interpreta argumentos CLI para geração dos ícones de favicon e PWA."""
    repo = resolve_repo_root()
    parser = argparse.ArgumentParser(description="Gera favicon e ícones PWA do projeto Minha Casa.")
    parser.add_argument(
        "--public-dir",
        type=Path,
        default=repo / "public",
        help="Diretório público onde os ícones finais serão gravados.",
    )
    parser.add_argument(
        "--brand-dir",
        type=Path,
        default=repo / "assets" / "brand",
        help="Diretório de origem para salvar o favicon.svg versionado.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada CLI do gerador de favicon e ícones PWA."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    files = generate_pwa_assets(args.public_dir, args.brand_dir)
    print(f"Favicon e ícones PWA gerados ({len(files)} arquivos) em {args.public_dir}:")
    for item in files:
        print(f"  - {item.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
