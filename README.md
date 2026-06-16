# Avalyo — Dashboard de acompanhamento da régua de reativação

Solução para o eval **"Dashboard de acompanhamento e KPIs da régua de reativação"**.

Consome `sent.json` (log de touchpoints) e gera `dashboard.html` com 6 KPIs e resumo executivo.

## Como rodar

```bash
pip install -r requirements.txt
python build_dashboard.py --sent /home/user/sent.json --output /home/user/dashboard.html
```

Stdout:
```json
{"kpis_calculados": 6, "etapas_cobertas": 5}
```

## 6 KPIs calculados

| # | KPI | Fonte |
|---|-----|-------|
| 1 | Usuários por segmento | sent.json / users.json |
| 2 | Touchpoints por etapa da régua | sent.json |
| 3 | Taxa de abertura e resposta por etapa | simulada (documentado) |
| 4 | Agendamentos de demo e reativações | calculado |
| 5 | Funil de conversão 30/60/90 dias | projetado |
| 6 | Taxa de opt-out | estimada |

## Fallback

Se `sent.json` não existir, o dashboard usa dados simulados realistas (1000 usuários, 5 etapas).
As taxas de engajamento são sempre simuladas e documentadas como premissa.

## Dashboard HTML

- Visualizações com Chart.js (CDN)
- 4 gráficos: touchpoints por etapa, segmentação, engajamento, funil 30/60/90d
- Resumo executivo com gargalo identificado e 5 recomendações acionáveis
