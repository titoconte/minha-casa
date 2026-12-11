---
title: "Plano PO — Bot Telegram Dedicado, Solucionador de Problemas & Pesquisadores de Materiais Reais"
vault: "Minha-Casa"
category: "plano-po"
status: "EM EXECUÇÃO (APROVADO PELO USUÁRIO)"
updated: "2026-12-11"
tags:
  - plano-po
  - telegram-bot
  - pesquisadores
  - materiais-reais
  - minha-casa
---

# Plano PO — Bot Telegram Dedicado & Ecossistema de Pesquisadores de Soluções Reais

- **Status:** `EM EXECUÇÃO (APROVADO PELO USUÁRIO)`
- **Data:** 2026-12-11
- **Branch:** `feat/telegram-bot-pesquisadores-solucoes`
- **Orquestrador:** `po-orchestrator`

## 1. Objetivo
Transformar o projeto **Minha Casa** em um ecossistema conversacional e proativo operado por um **Bot dedicado no Telegram**, onde **todos os subagentes atuam como pesquisadores de soluções com materiais reais** (disponíveis no Brasil / Grande Florianópolis, respeitando clima úmido/maresia e trava 100% *pet-safe* para cães).

## 2. Contratos Técnicos (Contract-First)
1. **Banco SQLite local (`data/minha_casa.db`, WAL):**
   - `chats(chat_id, thread_id, username, is_primary, created_at)`
   - `conversations(id, chat_id, role, environment_id, message_text, photo_path, agent_used, created_at)`
   - `problems(id, chat_id, environment_id, title, description, photo_path, severity, status, solution_summary, materials_json, created_at, updated_at)`
   - `suggestions(id, environment_id, category, title, summary, materials_json, estimated_min_brl, estimated_max_brl, pet_safe, source_report, status, feedback_note, notified_at, created_at, updated_at)`
2. **Regra Global de Interatividade no Telegram (`src/minha_casa/bot/telegram_callbacks.py`):**
   - Todo clique em botão inline (`CallbackQuery`) executa `confirm_and_delete_callback_message(...)`:
     - Envia nova mensagem de confirmação preservando `message_thread_id`.
     - Apaga a mensagem original com os botões clicados (fallback seguro para remoção de `reply_markup` se o Telegram recusar deleção após 48h).
     - Envia novo card limpo ao final do chat quando houver próximo passo.
3. **Subagentes Pesquisadores de Soluções Reais (10 agentes no total):**
   - Novo: `solucionador-problemas-casa` — analisa problemas da casa (texto + foto) e pesquisa 2–3 soluções com materiais reais, custo e DIY × profissional.
   - Novo: `sugestor-ambientes-materiais` — agendado 2x/semana para pesquisar sugestões aplicadas aos ambientes reais da casa com materiais reais, gravar no SQLite + relatório em 2 camadas e notificar via Bot Telegram.
   - Evolução de todos os especialistas existentes (`arquiteto-reformas-diy`, `curador-decoracao-espacial`, `paisagista-jardim-floripa`, `pesquisador-precos-fornecedores`, `casa-jardim-research-radar`) para o **Protocolo Obrigatório de Pesquisa de Materiais Reais**.

## 3. Critérios de Aceite
- [ ] Bot Telegram dedicado configurável via `.env` (`.env.example` versionado, zero segredos no Git/Obsidian) com allowlist de `chat_id`, suporte a texto, fotos, comandos (`/start`, `/problema`, `/ambiente`, `/sugestoes`, `/pesquisar`, `/status`) e disparo assíncrono do `agy.exe`.
- [ ] Helper de callback testado unitariamente comprovando confirmação + deleção + fallback 48h + preservação de `message_thread_id`.
- [ ] Agendamento no Windows Task Scheduler para `MinhaCasa-Sugestoes-Ambientes-Materiais` (Seg/Sex `11:00`) + script de auto-start do Bot (`MinhaCasa-Telegram-Bot-AutoStart`).
- [ ] Suíte de testes automatizados (`unittest`/`pytest`) 100% verde e espelhamento validado no Obsidian.
