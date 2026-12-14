---
title: "00-INDEX — Minha Casa (Reformas, Decoração & Jardinagem)"
vault: "Minha-Casa"
category: "index"
updated: "2026-12-14"
tags:
  - index
  - minha-casa
  - reformas
  - decoracao
  - jardinagem
  - florianopolis
---

# 00-INDEX — Minha Casa (Pequenas Reformas, Decoração & Jardinagem)

> [!tip] Workspace & Conexão com o Repositório
> - **Repositório local:** `c:\Users\titoc\OneDrive\Documentos\minha_Casa`
> - **GitHub (`origin`):** https://github.com/titoconte/minha-casa
> - **Branch principal:** `main` (consolidada com `feat/bootstrap-minha-casa-arquitetura` e `feat/telegram-bot-pesquisadores-solucoes`)
> - **Fonte de verdade estruturada:** `data/casa_estado.json`
> - **Fotos & Simulações Antes/Depois:** `assets/fotos-antes/` e `assets/simulacoes-depois/`
> - **Site no Ar (Vercel):** https://minha-casa-git-main-titoconte-5652s-projects.vercel.app/
> - **Portal Estático (Vercel):** `vercel.json` publica exclusivamente `public/` (gerado via `python scripts/build_public_portal.py` a partir de `docs/plans/*.html`, com `X-Robots-Tag: noindex, nofollow`)
> - **Sincronização automática Repo → Obsidian:** `python scripts/sync_obsidian.py`

## 1. Visão Geral, Diagnóstico & Gestão
- [[01-Perfil-da-Casa-e-Comodos|01 — Perfil da Casa, Restrições & Mapa de Cômodos]]
- [[05-Arquitetura-e-Subagentes|05 — Arquitetura de Subagentes, Automação & Guia de Uso com o Antigravity]]
- [[07-Catalogo-Plantas-e-Jardim|07 — Catálogo de Plantas, Zonas de Luz & Calendário de Jardim (Floripa)]]
- [[08-Orcamento-e-Compras|08 — Orçamento Consolidado & Lista de Compras]]

## 2. Planos do PO (`04-Planos-PO/`)
- [[04-Planos-PO/2026-12-14-plano-po-novas-plantas-pwa-favicon|Plano PO — Novas Plantas em Casa (16 Ativas), Web App Instalável (PWA) & Favicon (14/12/2026)]]
- [[04-Planos-PO/2026-12-12-plano-po-modulo-jardinagem-floripa-otimizacoes|Plano PO — Módulo de Jardinagem: Calendário 12 Meses (Floripa), Trava Pet-Safe, 1º Sábado Mensal & Checklist Quintal (12/12/2026)]]
- [[04-Planos-PO/2026-12-12-plano-po-jardim-indoor-poda-avisos|Plano PO — Expansão Horta, Cultivo Indoor, Frutíferas, Poda/Sazonalidade & Avisos Sábado 10h (12/12/2026)]]
- [[04-Planos-PO/2026-12-11-plano-po-portal-vercel-estatico|Plano PO — Portal Estático na Vercel para Planos Interativos (11/12/2026)]]
- [[04-Planos-PO/2026-12-11-plano-po-telegram-bot-e-pesquisadores-solucoes|Plano PO — Bot Telegram Dedicado, Solucionador de Problemas & Pesquisadores de Materiais Reais (11/12/2026)]]
- [[04-Planos-PO/2026-12-11-plano-po-diagnostico-e-roadmap-casa|Plano PO — Diagnóstico da Casa, Sprints por Ambiente & Evolução (11/12/2026)]]

## 3. Fichas por Ambiente (`06-Ambientes/`)
- [[06-Ambientes/jardim-quintal-varanda|Jardim / Quintal / Varanda (Sprint 01 — Ativo · Pet-Safe · R$ 1.500–5.000)]]
- [[06-Ambientes/template-ambiente|Template Padrão de Ficha de Ambiente (Reforma + Decoração + Plantas)]]

## 4. Bot Telegram & Agendamentos Automáticos (Ativos no Windows Task Scheduler)
- **Bot Dedicado Telegram (`@cuidador_casa_bot` · https://t.me/cuidador_casa_bot · `MinhaCasa-Telegram-Bot-AutoStart`):** conversas livres, fotos, `/jardim`, `/sos`, `/insumos`, `/problema`, `/sugestoes`, `/pesquisar`, `/ambiente` com helper anti-poluição de botões (`confirm_and_delete_callback_message`).
- **Avisos de Jardinagem Sábado 10h (`MinhaCasa-Avisos-Jardim-Sabado`):** **Todos os Sábados às `10:00`** — lembrete curto e prático com clima real de Floripa, botões rápidos (`✅ Já fiz` / `⏰ Adiar`), trava pet-safe contra torta de mamona e **Resumo Mensal integrado no 1º sábado do mês** (sem spam).
- **Sugestões de Ambientes com Materiais Reais (`02-Pesquisas/`):** tarefa `MinhaCasa-Sugestoes-Ambientes-Materiais` (**Segundas e Sextas `11:00`**) — grava no SQLite e envia cards interativos no Telegram.
- **Radar Semanal (`02-Pesquisas/`):** tarefa `MinhaCasa-CasaJardim-Research-Radar` (**Quartas `13:00`**) — relatórios em 2 camadas + encadeamento PO.
- **Auditorias UX/UI (`03-Auditorias-UX-UI/`):** tarefa `MinhaCasa-UX-UI-Auditor` (**Quartas `13:35`**) — relatórios em 2 camadas + encadeamento PO.
