---
title: "Plano PO — Novas Plantas da Casa, Web App Instalável (PWA) & Favicon"
vault: "Minha-Casa"
category: "plano-implementacao"
status: "APROVADO E EM EXECUÇÃO"
date: "2026-12-14"
tags:
  - minha-casa
  - jardinagem
  - pwa
  - favicon
  - pet-safe
  - florianopolis
  - plano-po
---

# Plano PO (Contract-First) — Novas Plantas em Casa, Web App Instalável (PWA) & Favicon

- **Branch publicada:** `feat/novas-plantas-pwa-favicon`
- **Solicitação direta do usuário (14/12/2026):**
  1. Atualizar o app **Minha Casa** com todas as novas plantas e informações registradas nas conversas recentes no Telegram (`12/12` a `14/12`, incluindo ida ao Junkes Garden Center e fotos SOS da Maranta-cinza).
  2. Transformar o portal estático da Vercel (`public/`) em um **Web App Instalável (PWA)** completo (`site.webmanifest`, Service Worker `sw.js` com cache offline no quintal, meta tags iOS/Android e botão nativo **"📲 Instalar App"**).
  3. Criar **favicon completo e ícones de app** com identidade visual própria da **Minha Casa** (paleta `#1f4b38` verde-floresta, `#c86d45` terracota e `#f6f4ee` creme).

---

## 1. Inventário Real das Novas Plantas & Atualizações (`12/12–14/12`)

### 10 Novas Espécies Adicionadas (Todas Já em Casa)
1. **Ora-pro-nóbis** (*Pereskia aculeata*) — `em-casa`, 100% Pet-Safe *(atenção aos espinhos: limpar primeiros 80 cm de caule e recolher ramos podados)*, Zona 3 Sol Pleno; ação ativa: arrancar matinhos do vaso e enriquecer solo com Carolina Soil + Húmus + Bokashi pet-safe.
2. **Campânula** (*Campanula sp.* / Flor-de-sino) — `em-casa`, 100% Pet-Safe, Zona 5 Indoor *(canto interno bem iluminado e ventilado, sem sol forte da tarde, sem água no pratinho)*.
3. **Abacaxi** (*Ananas comosus*) — `em-casa`, 100% Pet-Safe *(folhas pontudas/serrilhadas: fora da rota de corrida dos cães)*, Zona 3 Sol Pleno (já estava na terra; não cobrir o miolo central).
4. **Boldo** (*Plectranthus barbatus / neochilus*) — `em-casa`, **NÃO Pet-Safe** *(óleos essenciais/forscolina irritam estômago/fígado de cães → manter elevado/muro em vaso exclusivo 25–30 cm)*.
5. **Manjericão** (*Ocimum basilicum*) — `em-casa`, 100% Pet-Safe, Zona 3 Sol Pleno, vaso individual 20–25 cm *(terra úmida, separado de Alecrim/Tomilho/Orégano; ótimo vizinho da Couve; beliscar flores)*.
6. **Orégano** (*Origanum vulgare*) — `em-casa`, **NÃO Pet-Safe** *(óleos essenciais irritam cães → elevado)*, Zona 4 Sol Elevado — **consórcio na jardineira mediterrânea elevada com Alecrim + Tomilho** (70–80% Carolina Soil + 20–30% perlita/areia + Bokashi pet-safe misturado na terra).
7. **Couve** (*Brassica oleracea*) — `em-casa`, 100% Pet-Safe, Zona 3 Sol Pleno/Manhã, vaso fundo 15–20 L ou canteiro, terra rica + úmida, parceira do Manjericão, Óleo de Neem no fim da tarde se aparecer lagarta/pulgão.
8. **Peixinho-da-horta** (*Stachys byzantina*) — `em-casa`, 100% Pet-Safe, Zona 3 Sol Pleno ventilado/beiral, vaso separado largo 25–30 cm (cuia/bacia), **nunca molhar as folhas aveludadas**.
9. **Pimenta Biquinho** (*Capsicum chinense*) — `em-casa`, **NÃO Pet-Safe** *(folhas e frutos podem irritar estômago dos cães mesmo sem arder → vaso elevado com pratinho largo)*, Zona 4 Sol Elevado.
10. **Maranta-cinza / Ctenanthe** (*Ctenanthe setosa*) — `em-casa-em-tratamento`, 100% Pet-Safe, Zona 5 Indoor / Meia-sombra clara; **SOS ativo (14/12):** cochonilha-farinhenta na base da folha/bordas → isolar vaso, limpar com álcool 70% + detergente neutro (Ypê), borrifar Forth Defende Óleo de Neem 1x/semana por 3 semanas no fim da tarde e trocar substrato compacto por mistura aerada (Carolina Soil + casca de pínus fina).

### Espécies Existentes Promovidas para `em-casa` (Total: 16 em Casa)
- **Alecrim**, **Tomilho**, **Capim-limão / Capim-cidreira** *(alerta tóxico ASPCA + folhas cortantes)*, **Orquídea Phalaenopsis** (além de **Mirtilo ~1m** e **Pé de Amora ~1m** já marcadas).
- **Melancia:** explicitamente descartada pelo usuário (não incluída).
- **Insumos comprados no Junkes Garden (12/12):** `Carolina Soil` e `Forth Bokashi` marcados como disponíveis (`ok`) na lista rápida de insumos.

---

## 2. Contrato PWA Instalável & Favicon

| Artefato | Caminho Público (`public/`) | Finalidade |
| --- | --- | --- |
| Vetor escalável | `/favicon.svg` | Navegadores modernos (SVG nítido em qualquer DPI) |
| Ícone legado multi-res | `/favicon.ico` | 16×16, 32×32 e 48×48 (abas e favoritos) |
| Favicon PNG alta definição | `/favicon-96x96.png` | 96×96 PNG com transparência |
| Apple Touch Icon | `/apple-touch-icon.png` | 180×180 PNG para "Adicionar à Tela de Início" no iOS |
| Ícones PWA Android/Desktop | `/web-app-manifest-192x192.png`, `/web-app-manifest-512x512.png` | 192×192 e 512×512 (`any` + `maskable` com safe-zone) |
| Web App Manifest | `/site.webmanifest` | `display: "standalone"`, `start_url: "/"`, `theme_color: "#1f4b38"`, shortcuts |
| Service Worker Offline | `/sw.js` | Cache offline do portal + planos HTML + ícones; network-first para Open-Meteo |
| Prompt de Instalação | `public/index.html` e `plano-horta-temperos-floripa.html` | Botão **"📲 Instalar App"** (`beforeinstallprompt` + guia rápido iOS Safari) |

---

## 3. Quebra em Tasks Atômicas (1 Commit por Task)
1. **Task 1 (Contrato & Documentação):** Atualizar `data/casa_estado.json` (`v1.3.0`), `docs/07-Catalogo-Plantas-e-Jardim.md`, `docs/00-INDEX.md` e este Plano PO.
2. **Task 2 (Favicon & Ícones PWA):** Criar `scripts/generate_pwa_assets.py` (gerador determinístico SVG + Pillow supersampled) e gerar `assets/brand/favicon.svg` + conjunto completo de ícones.
3. **Task 3 (App Web Novas Plantas + PWA UI):** Atualizar `docs/plans/plano-horta-temperos-floripa.html` com todas as 53 plantas (16 em casa), consórcios atualizados, SOS Maranta-cinza, diário/insumos, tags de favicon/manifest, botão "Instalar App" e registro do Service Worker.
4. **Task 4 (Portal Estático PWA & Vercel):** Atualizar `scripts/build_public_portal.py` e `vercel.json` para gerar/validar `site.webmanifest`, `sw.js`, ícones PWA e `public/index.html` instalável, mantendo `X-Robots-Tag: noindex, nofollow` e privacidade rígida.
5. **Task 5 (Testes QA & Segurança):** Expandir `tests/test_jardim_e_avisos.py` e `tests/test_portal_vercel.py` validando novas plantas, PWA manifest/SW, dimensões reais dos ícones e allowlist estrita de arquivos públicos.
6. **Task 6 (Obsidian, Gate Final & Publicação):** Sincronizar Obsidian (`scripts/sync_obsidian.py`), validar `python -m unittest discover -s tests -v` (100% verde) e publicar na `main` para deploy na Vercel.
