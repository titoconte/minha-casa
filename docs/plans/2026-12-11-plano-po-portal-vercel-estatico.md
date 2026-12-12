---
title: "Plano PO — Portal Estático na Vercel para Planos Interativos (11/12/2026)"
vault: "Minha-Casa"
category: "plano-po"
status: "CONCLUIDO"
created: "2026-12-11"
updated: "2026-12-11"
branch: "feat/vercel-static-portal-planos"
tags:
  - plano-po
  - vercel
  - portal-web
  - minha-casa
---

# Plano PO — Portal Estático na Vercel para Planos Interativos

> [!success] Site Publicado
> **URL no ar:** https://minha-casa-git-main-titoconte-5652s-projects.vercel.app/

## 1. Objetivo & Escopo
Permitir acesso rápido pelo celular e navegador aos planos HTML interativos do projeto **Minha Casa** via **Vercel**, sem quebrar o deploy por causa do `requirements.txt` do bot Python e sem expor arquivos privados (`.env`, `data/casa_estado.json`, `data/minha_casa.db`, `logs/` ou `assets/fotos-antes/`).

## 2. Decisões Arquiteturais (Contract-First)
1. **Isolamento estrito de publicação (`outputDirectory: "public"`):** o arquivo `vercel.json` define `framework: null`, `buildCommand: ""`, `outputDirectory: "public"` e `cleanUrls: true`. Somente os arquivos explicitamente compilados para `public/` ficam acessíveis na Vercel.
2. **Privacidade & No-Index:** cabeçalhos HTTP `X-Robots-Tag: noindex, nofollow`, `X-Content-Type-Options: nosniff` e `Referrer-Policy: no-referrer` para evitar indexação em motores de busca.
3. **Fonte de verdade única (`docs/plans/*.html` → `public/planos/`):** o script determinístico `scripts/build_public_portal.py` sincroniza todos os planos HTML de `docs/plans/` para `public/planos/`, valida ausência de dados sensíveis e regenera automaticamente `public/index.html` com catálogo responsivo.
4. **Separação de responsabilidades:** o bot Telegram (`@cuidador_casa_bot`), SQLite e agendamentos seguem 100% locais no PC via Windows Task Scheduler.

## 3. Critérios de Aceite
- `vercel.json` configurado para publicação estática exclusiva de `public/` com `cleanUrls` e `X-Robots-Tag: noindex, nofollow`.
- `public/index.html` lista automaticamente o plano da horta (`public/planos/plano-horta-temperos-floripa.html`) e futuros planos HTML com design mobile-first consistente.
- `python scripts/build_public_portal.py --check` retorna código `0`.
- Suíte automatizada (`tests/test_portal_vercel.py` + testes existentes) passa 100% garantindo sincronia e ausência de arquivos sensíveis em `public/`.
- Documentação espelhada no Obsidian (`python scripts/sync_obsidian.py --check` retorna `0`).
