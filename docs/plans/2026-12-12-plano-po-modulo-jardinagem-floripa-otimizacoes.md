---
title: "Plano PO — Módulo de Jardinagem: Poda, Sazonalidade 12 Meses (Floripa), Mirtilo/Amora e Avisos de Sábado 10h (12/12/2026)"
vault: "Minha-Casa"
category: "plano-po"
status: "CONCLUIDO"
created: "2026-12-12"
updated: "2026-12-12"
branch: "feat/otimizacoes-modulo-jardinagem-floripa"
tags:
  - plano-po
  - jardinagem
  - mirtilo
  - amora
  - sazonalidade
  - floripa
  - pet-safe
  - telegram
  - minha-casa
---

# Plano PO — Otimizações do Módulo de Jardinagem: Poda, Sazonalidade (Floripa), Mirtilo/Amora e Avisos de Sábado 10h

> [!info] Contexto & Evolução
> Otimização sobre a entrega base (`2026-12-12-plano-po-jardim-indoor-poda-avisos.md`), fechando todas as lacunas do escopo de execução solicitado em `12/12/2026`: trava programática real contra torta de mamona, calendário completo de 12 meses para Florianópolis, formato curto nos sábados normais + resumo mensal integrado no 1º sábado do mês (anti-spam), e guia mobile de quintal com fichas rápidas de Mirtilo/Amora + checklist interativo de sábado.

## 1. Escopo Executado (Fase 1 — Core)
1. **Cadastro de Mirtilo e Amora + Trava Programática Pet-Safe:**
   - Enriquecimento de `Mirtilo` e `Pé de Amora` em `data/casa_estado.json` com solo, sol, poda, adubação pet-safe e trava explícita contra torta de mamona.
   - Trava programática (`validate_pet_safe_garden_input`) em `src/minha_casa/core/garden_schedule.py`, aplicada na camada SQLite (`src/minha_casa/core/db.py`) e no formulário web do Diário, bloqueando qualquer registro contendo `torta de mamona`, `mamona` ou `ricinus` e sugerindo alternativas 100% seguras (húmus de minhoca, Forth Bokashi pet-safe, Forth Frutas).
2. **Calendário Completo de 12 Meses para Florianópolis (`FLORIPA_12_MONTH_CALENDAR`):**
   - Granularidade mensal de Janeiro a Dezembro calibrada ao clima subtropical úmido de Floripa (`Cfa`): drenagem e prevenção de fungos/oídio no verão úmido, redução de regas no outono, janela principal de poda de Mirtilo e Amora (Jul/Ago) + proteção contra vento sul no inverno, e retomada de adubação orgânica/brotação na primavera.
   - Seletor visual dos 12 meses (Jan–Dez) na aba **Cuidados → Mês & Poda** do portal web, com o mês corrente destacado automaticamente.
3. **Avisos Automáticos aos Sábados às 10h no Telegram (Sem Spam):**
   - **Sábado regular (`dia > 7`):** lembrete curto e prático com clima real de Floripa, 2–3 checagens objetivas do quintal, alerta de insumos acabando e botões rápidos (`✅ Fiz a rotina` / `⏰ Adiar`).
   - **1º Sábado do mês (`dia <= 7`):** agrega o **Resumo Mensal de Floripa** na mesma mensagem (janela de poda, ciclo de adubação pet-safe, revisão do pH ácido do Mirtilo e foco do mês) para nunca gerar spam extra.
   - **Continuidade de adiamentos + Idempotência:** carrega lembrete gentil quando o sábado anterior foi adiado (`snoozed`) e impede envio duplicado acidental no mesmo dia (exceto com `--force`).
4. **Guia Visual no Celular para Consulta Direta no Quintal:**
   - Bloco de acesso em 1 toque para **🫐 Mirtilo & 🍇 Pé de Amora (Em Casa)** + filtro rápido `🏡 Em Casa (2)` na aba Plantas.
   - **Checklist Interativo de Sábado no Quintal** na aba **Cuidados**, salvo semanalmente no `localStorage`, com barra de progresso e reset rápido.

## 2. Extras Opcionais Separados em Fase 2 (Backlog Opcional)
- **Diário de Fotos Antes/Depois por Planta:** galeria comparativa local/bot vinculando fotos mensais ao histórico do Mirtilo, Amora e flores indoor.
- **Alerta Preventivo de Fungos (Índice Umidade + Chuva Contínua):** gatilho automático baseado em dias consecutivos de chuva + umidade relativa > 80% em Floripa.
- **Guia Rápido de Pragas Pet-Safe (Expandido):** cartões visuais de sintomas (cochonilha, pulgão, ácaro, oídio, clorose por pH no Mirtilo) com receitas medidas de óleo de neem, sabão de potássio e calda de bicarbonato.

## 3. Critérios de Aceite & Gate de QA
- Trava programática contra `torta de mamona` testada em Python (`garden_schedule` + `MinhaCasaDB`) e presente no portal web.
- Calendário dos 12 meses validado para todos os meses `1..12` e modo **1º sábado do mês** vs **sábado curto** testado com datas reais.
- Portal estático sincronizado (`python scripts/build_public_portal.py --check`), Obsidian espelhado (`python scripts/sync_obsidian.py --check`) e suíte `python -m unittest discover -s tests -v` 100% verde.
