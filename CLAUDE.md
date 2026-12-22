# Brasileirão Predictions

Prevê o resultado do mandante (M/E/V) na Série A. O plano por fases fica em `plan/PLANO.md`, só na máquina local (gitignored).

## Verificação

Antes de dar uma mudança como pronta:

```shell
uv run ruff check . && uv run ruff format --check . && uv run pytest
uv run brasileirao-predictions            # cobertura: 380 jogos por temporada desde 2006 (2016 = 379)
uv run brasileirao-predictions processar  # gera data/processed/partidas.parquet
```

## Convenções

- Código, testes, docs e commits em português. Conventional Commits (`feat:`, `fix:`...).
- Cada fase do plano é um PR pequeno, aberto só depois de rodar a condição de término.
- `data/raw/` nunca é editado. Coletado vai para `data/external/`, gerado para `data/processed/`.

## Decisões

- Temporada = ano da data, exceto jan–fev/2021 (temporada 2020). Não detectar por intervalo entre jogos.
- As regras de "0 = dado ausente" ficam só em `limpar()`. O resto do código usa `NaN` e nunca reinterpreta zeros. `chutes == 0` com outras estatísticas presentes é um zero real.
- Treino 2015–2024, validação 2025, teste 2026. Janela de 5 jogos zerada a cada temporada. Nunca usar split aleatório nem ajustar o split até o modelo passar.
- Baseline 2015+: M 48,3%, E 26,9%, V 24,9%. Se nenhum modelo superar em log-loss e F1 macro, registrar isso como resultado.
