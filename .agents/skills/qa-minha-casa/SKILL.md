---
name: qa-minha-casa
description: Gate automatizado de qualidade do projeto Minha Casa. Valida contratos de dados (casa_estado.json), integridade das regras/subagentes, formato 2 camadas dos relatórios e espelhamento no vault Obsidian Minha-Casa.
---

# QA Gate — Minha Casa

## Missão
Garantir que toda alteração em scripts, contratos de dados, documentação de ambientes, pesquisas ou futuro painel web do **Minha Casa** passe por validação automatizada e mantenha sincronia exata com o Obsidian.

## Checklist Obrigatório antes de Concluir qualquer Task
1. Executar `python -m unittest discover -s tests -v` e garantir 100% dos testes passando.
2. Validar o schema de `data/casa_estado.json` (JSON válido, chaves obrigatórias, tipos consistentes, zero segredos/dados sensíveis).
3. Validar todos os relatórios em `docs/pesquisas/` e `docs/auditorias/` (se existirem) quanto às 2 camadas obrigatórias (`Camada 1` e `Camada 2`).
4. Rodar `python scripts/sync_obsidian.py --check` (ou sincronizar) garantindo que o vault `C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\` esteja atualizado e indexado em `00-INDEX.md`.
5. Verificar `git status` e garantir commits atômicos por task, sem arquivos temporários ou logs (`logs/`) rastreados no Git.
