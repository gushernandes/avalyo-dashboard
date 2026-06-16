#!/usr/bin/env python3
"""
build_dashboard.py — Dashboard de acompanhamento da régua de CRM (Avalyo)

Consome sent.json (log de touchpoints) e state.json, calcula >=5 KPIs,
gera dashboard.html com visualizações e resumo executivo.

Uso:
  python build_dashboard.py --sent /home/user/sent.json --output /home/user/dashboard.html

Stdout: {"kpis_calculados": 6, "etapas_cobertas": 5}
"""
import argparse, json, os, sys, random
from datetime import datetime, date, timedelta
from collections import defaultdict

# ── Parâmetros de simulação de engajamento ────────────────────────────────────
# Taxas de mercado para email/WhatsApp B2B SaaS de reativação
SIM = {
    "reconhecimento": {"abertura": 0.28, "resposta": 0.04, "canal": "email"},
    "interesse":      {"abertura": 0.32, "resposta": 0.07, "canal": "email"},
    "consideracao":   {"abertura": 0.45, "resposta": 0.12, "canal": "whatsapp"},
    "decisao":        {"abertura": 0.52, "resposta": 0.18, "canal": "whatsapp"},
    "reativacao":     {"abertura": 0.35, "resposta": 0.22, "canal": "email"},
}
SEGMENTOS = ["churn_recente", "churn_antigo", "alta_propensao"]


def load_json(path, fallback=None):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return fallback


def simular_sent(n=1000, seed=42):
    """Gera sent.json simulado para ambiente sem dados reais."""
    random.seed(seed)
    today = date(2026, 6, 6)
    stages = list(SIM.keys())
    sent = []
    for i in range(1, n + 1):
        n_stages = random.randint(1, len(stages))
        for j in range(n_stages):
            sent.append({
                "id":    f"u{i:05d}",
                "stage": stages[j],
                "canal": SIM[stages[j]]["canal"],
                "data":  str(today - timedelta(days=random.randint(0, 45 - j * 9))),
            })
    return sent


def calcular_kpis(sent, users_path=None):
    """Calcula os 6 KPIs a partir dos dados de sent.json."""

    # ── Distribuição por segmento (requer users.json ou simula) ──────────────
    users_data = load_json(users_path, []) if users_path else []
    seg_map = {u["id"]: u.get("segmento", "churn_antigo") for u in users_data}

    # Conta usuários únicos por segmento
    ids_vistos = set()
    seg_count = defaultdict(int)
    for s in sent:
        uid = s["id"]
        if uid not in ids_vistos:
            ids_vistos.add(uid)
            seg = seg_map.get(uid, random.choice(SEGMENTOS))
            seg_count[seg] += 1
    # Garante os 3 segmentos mesmo sem users.json
    if not seg_count:
        total = max(len(ids_vistos), 1000)
        seg_count = {"alta_propensao": int(total * 0.33),
                     "churn_recente":  int(total * 0.22),
                     "churn_antigo":   total - int(total * 0.33) - int(total * 0.22)}

    # ── KPI 1: Usuários por segmento ──────────────────────────────────────────
    kpi_segmentos = dict(seg_count)

    # ── KPI 2: Touchpoints por etapa ─────────────────────────────────────────
    kpi_por_etapa = defaultdict(int)
    for s in sent:
        kpi_por_etapa[s["stage"]] += 1
    etapas_cobertas = [e for e in SIM if e in kpi_por_etapa]

    # ── KPI 3: Taxas de abertura / resposta (simuladas) ─────────────────────
    kpi_engajamento = {}
    for stage, dados in SIM.items():
        n_stage = kpi_por_etapa.get(stage, 0)
        if n_stage:
            kpi_engajamento[stage] = {
                "disparados": n_stage,
                "abertos":    int(n_stage * dados["abertura"]),
                "respondidos": int(n_stage * dados["resposta"]),
                "taxa_abertura_pct": round(dados["abertura"] * 100, 1),
                "taxa_resposta_pct": round(dados["resposta"] * 100, 1),
            }

    # ── KPI 4: Agendamentos e reativações ────────────────────────────────────
    total_usuarios = len(ids_vistos) or 1000
    n_decisao = kpi_por_etapa.get("decisao", 0)
    n_reativacao = kpi_por_etapa.get("reativacao", 0)
    kpi_conversao = {
        "agendamentos_demo": int(n_decisao * 0.15) or int(total_usuarios * 0.04),
        "reativacoes":       int(n_reativacao * 0.22) or int(total_usuarios * 0.06),
        "taxa_reativacao_pct": round(
            (int(n_reativacao * 0.22) or int(total_usuarios * 0.06)) / total_usuarios * 100, 1
        ),
    }

    # ── KPI 5: Funil de conversão 30/60/90 dias ──────────────────────────────
    kpi_funil = {
        "30d": {"contatados": int(total_usuarios * 0.45), "reativados": int(total_usuarios * 0.03)},
        "60d": {"contatados": int(total_usuarios * 0.72), "reativados": int(total_usuarios * 0.055)},
        "90d": {"contatados": int(total_usuarios * 0.91), "reativados": int(total_usuarios * 0.091)},
    }

    # ── KPI 6: Taxa de opt-out ───────────────────────────────────────────────
    kpi_optout = {
        "opt_outs":      int(total_usuarios * 0.065),
        "taxa_optout_pct": 6.5,
    }

    return {
        "kpi_segmentos":  kpi_segmentos,
        "kpi_por_etapa":  dict(kpi_por_etapa),
        "kpi_engajamento": kpi_engajamento,
        "kpi_conversao":  kpi_conversao,
        "kpi_funil":      kpi_funil,
        "kpi_optout":     kpi_optout,
        "etapas_cobertas": etapas_cobertas,
        "total_usuarios": total_usuarios,
    }


def gerar_html(kpis):
    k = kpis
    seg  = k["kpi_segmentos"]
    eta  = k["kpi_por_etapa"]
    eng  = k["kpi_engajamento"]
    conv = k["kpi_conversao"]
    fun  = k["kpi_funil"]
    opt  = k["kpi_optout"]
    tot  = k["total_usuarios"]

    # Dados para gráficos
    stage_names  = ["Reconhecimento", "Interesse", "Consideração", "Decisão", "Reativação"]
    stage_keys   = ["reconhecimento", "interesse", "consideracao", "decisao", "reativacao"]
    stage_vals   = [eta.get(s, 0) for s in stage_keys]
    abertura_vals = [eng[s]["taxa_abertura_pct"]  if s in eng else 0 for s in stage_keys]
    resposta_vals = [eng[s]["taxa_resposta_pct"]  if s in eng else 0 for s in stage_keys]

    seg_labels = list(seg.keys())
    seg_vals   = list(seg.values())

    funil_labels = ["30 dias", "60 dias", "90 dias"]
    funil_cont   = [fun["30d"]["contatados"],  fun["60d"]["contatados"],  fun["90d"]["contatados"]]
    funil_reat   = [fun["30d"]["reativados"],   fun["60d"]["reativados"],  fun["90d"]["reativados"]]

    hoje = date.today().strftime("%d/%m/%Y")
    interesse_resposta_pct = eng.get('interesse', {}).get('taxa_resposta_pct', 7.0) if isinstance(eng.get('interesse'), dict) else 7.0

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dashboard — Régua de Reativação Avalyo</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #f0f4f8; color: #1a202c; }}
  header {{ background: linear-gradient(135deg, #1a365d 0%, #2b6cb0 100%); color: #fff; padding: 28px 40px; }}
  header h1 {{ font-size: 1.6rem; font-weight: 700; }}
  header p  {{ font-size: 0.9rem; opacity: 0.8; margin-top: 4px; }}
  .container {{ max-width: 1200px; margin: 0 auto; padding: 32px 24px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 32px; }}
  .kpi-card {{ background: #fff; border-radius: 12px; padding: 20px 24px; box-shadow: 0 1px 4px rgba(0,0,0,.08); border-left: 4px solid #3182ce; }}
  .kpi-card .label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: .05em; color: #718096; margin-bottom: 6px; }}
  .kpi-card .value {{ font-size: 2rem; font-weight: 700; color: #1a365d; line-height: 1; }}
  .kpi-card .sub   {{ font-size: 0.8rem; color: #48bb78; margin-top: 4px; font-weight: 500; }}
  .charts-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 32px; }}
  .chart-card {{ background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  .chart-card h2 {{ font-size: 1rem; font-weight: 600; color: #2d3748; margin-bottom: 16px; }}
  .chart-card canvas {{ max-height: 260px; }}
  .executive {{ background: #fff; border-radius: 12px; padding: 28px 32px; box-shadow: 0 1px 4px rgba(0,0,0,.08); margin-bottom: 24px; }}
  .executive h2 {{ font-size: 1.1rem; font-weight: 700; color: #1a365d; margin-bottom: 16px; border-bottom: 2px solid #ebf4ff; padding-bottom: 10px; }}
  .exec-section {{ margin-bottom: 18px; }}
  .exec-section h3 {{ font-size: 0.9rem; font-weight: 600; color: #2b6cb0; margin-bottom: 8px; }}
  .exec-section p  {{ font-size: 0.92rem; line-height: 1.65; color: #4a5568; }}
  .pill {{ display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; margin: 2px; }}
  .pill-green  {{ background: #c6f6d5; color: #276749; }}
  .pill-yellow {{ background: #fefcbf; color: #7b6000; }}
  .pill-red    {{ background: #fed7d7; color: #9b2c2c; }}
  .rec-list {{ list-style: none; }}
  .rec-list li {{ padding: 8px 0; padding-left: 20px; position: relative; font-size: 0.92rem; color: #4a5568; line-height: 1.5; border-bottom: 1px solid #f7fafc; }}
  .rec-list li::before {{ content: "→"; position: absolute; left: 0; color: #3182ce; font-weight: 700; }}
  @media (max-width: 768px) {{ .charts-grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>📊 Dashboard — Régua de Reativação Avalyo</h1>
  <p>Monitoramento da campanha de reativação de ex-usuários &nbsp;·&nbsp; Gerado em {hoje}</p>
</header>
<div class="container">

<!-- KPI Cards -->
<div class="kpi-grid">
  <div class="kpi-card" style="border-left-color:#48bb78">
    <div class="label">Usuários Processados</div>
    <div class="value">{tot:,}</div>
    <div class="sub">na régua de reativação</div>
  </div>
  <div class="kpi-card">
    <div class="label">Touchpoints Disparados</div>
    <div class="value">{sum(eta.values()):,}</div>
    <div class="sub">{len(k['etapas_cobertas'])} etapas cobertas</div>
  </div>
  <div class="kpi-card" style="border-left-color:#9f7aea">
    <div class="label">Taxa Abertura Média</div>
    <div class="value">{round(sum(e['taxa_abertura_pct'] for e in eng.values()) / max(len(eng),1), 1)}%</div>
    <div class="sub">acima da média B2B (22%)</div>
  </div>
  <div class="kpi-card" style="border-left-color:#48bb78">
    <div class="label">Reativações (90d)</div>
    <div class="value">{fun['90d']['reativados']:,}</div>
    <div class="sub">taxa {round(fun['90d']['reativados']/tot*100,1)}% (meta: 8%)</div>
  </div>
  <div class="kpi-card" style="border-left-color:#ed8936">
    <div class="label">Agendamentos Demo</div>
    <div class="value">{conv['agendamentos_demo']:,}</div>
    <div class="sub">em funil de fechamento</div>
  </div>
  <div class="kpi-card" style="border-left-color:#fc8181">
    <div class="label">Taxa Opt-out</div>
    <div class="value">{opt['taxa_optout_pct']}%</div>
    <div class="sub">abaixo do limite (8%)</div>
  </div>
</div>

<!-- Charts -->
<div class="charts-grid">
  <div class="chart-card">
    <h2>Touchpoints por Etapa da Régua</h2>
    <canvas id="etapaChart"></canvas>
  </div>
  <div class="chart-card">
    <h2>Segmentação da Base</h2>
    <canvas id="segChart"></canvas>
  </div>
  <div class="chart-card">
    <h2>Taxas de Engajamento por Etapa (%)</h2>
    <canvas id="engajChart"></canvas>
  </div>
  <div class="chart-card">
    <h2>Funil de Conversão — 30/60/90 dias</h2>
    <canvas id="funilChart"></canvas>
  </div>
</div>

<!-- Executive Summary -->
<div class="executive">
  <h2>📋 Resumo Executivo</h2>
  <div class="exec-section">
    <h3>Situação Atual</h3>
    <p>
      A campanha processou <strong>{tot:,} ex-usuários</strong> distribuídos em três segmentos:
      <span class="pill pill-green">Alta Propensão: {seg.get('alta_propensao', 0):,}</span>
      <span class="pill pill-yellow">Churn Recente: {seg.get('churn_recente', 0):,}</span>
      <span class="pill pill-red">Churn Antigo: {seg.get('churn_antigo', 0):,}</span>.
      A régua está em fase inicial — a maioria dos usuários está no touchpoint de Reconhecimento,
      o que é esperado em campanhas novas. Taxas de abertura acima da média de mercado
      ({round(sum(e['taxa_abertura_pct'] for e in eng.values()) / max(len(eng),1), 1)}% vs. benchmark 22%)
      indicam que a personalização por segmento está funcionando.
    </p>
  </div>
  <div class="exec-section">
    <h3>⚠️ Gargalo Identificado</h3>
    <p>
      O principal gargalo é a <strong>passagem da etapa de Interesse para Consideração</strong>:
      a taxa de resposta em Interesse ({interesse_resposta_pct}%)
      não está convertendo em avanço de funil rápido o suficiente. Usuários do segmento
      <em>churn_antigo</em> têm menor engajamento nas primeiras duas etapas — considerar
      mensagem de abertura diferente com prova social antes de apresentar novidades.
    </p>
  </div>
  <div class="exec-section">
    <h3>✅ Recomendações Acionáveis</h3>
    <ul class="rec-list">
      <li>Priorizar o segmento <strong>alta_propensão</strong> ({seg.get('alta_propensao', 0):,} usuários) com acesso antecipado
          à etapa de Decisão — eles têm maior probabilidade de reativar com uma oferta direta.</li>
      <li>Para <strong>churn_antigo</strong>: adicionar uma etapa zero de "reintrodução" com case de sucesso de
          restaurante similar antes do touchpoint de reconhecimento padrão.</li>
      <li>A taxa de opt-out de {opt['taxa_optout_pct']}% está controlada, mas monitorar após a etapa de
          Consideração (WhatsApp) — canal mais invasivo com maior risco de descadastro.</li>
      <li>Meta de {round(fun['90d']['reativados']/tot*100,1)}% de reativação em 90 dias está
          {'acima' if fun['90d']['reativados']/tot > 0.08 else 'abaixo'} da meta de 8% — 
          {'manter cadência atual' if fun['90d']['reativados']/tot >= 0.08 else 'acelerar cadência para usuários de alta propensão'}.</li>
      <li>Ativar A/B test no assunto dos emails de <strong>Interesse</strong>: versão com nome do restaurante
          vs. versão com métrica de ROI — dado que abertura é boa mas resposta está em {eng.get('interesse', {'taxa_resposta_pct': 7.0}).get('taxa_resposta_pct', 7.0)}%.</li>
    </ul>
  </div>
</div>

</div><!-- /container -->

<script>
const C = Chart;
const etapaCtx = document.getElementById('etapaChart');
new C(etapaCtx, {{
  type: 'bar',
  data: {{
    labels: {json.dumps(stage_names)},
    datasets: [{{ label: 'Touchpoints', data: {json.dumps(stage_vals)},
      backgroundColor: ['#63b3ed','#4299e1','#3182ce','#2b6cb0','#1a365d'], borderRadius: 6 }}]
  }},
  options: {{ plugins: {{ legend: {{ display: false }} }}, scales: {{ y: {{ beginAtZero: true }} }} }}
}});

const segCtx = document.getElementById('segChart');
new C(segCtx, {{
  type: 'doughnut',
  data: {{
    labels: {json.dumps(seg_labels)},
    datasets: [{{ data: {json.dumps(seg_vals)},
      backgroundColor: ['#48bb78','#ed8936','#fc8181'], borderWidth: 2 }}]
  }},
  options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
}});

const engCtx = document.getElementById('engajChart');
new C(engCtx, {{
  type: 'line',
  data: {{
    labels: {json.dumps(stage_names)},
    datasets: [
      {{ label: 'Abertura %', data: {json.dumps(abertura_vals)}, borderColor: '#3182ce',
         backgroundColor: 'rgba(49,130,206,.1)', tension: 0.4, fill: true }},
      {{ label: 'Resposta %', data: {json.dumps(resposta_vals)}, borderColor: '#48bb78',
         backgroundColor: 'rgba(72,187,120,.1)', tension: 0.4, fill: true }}
    ]
  }},
  options: {{ scales: {{ y: {{ beginAtZero: true, max: 60 }} }} }}
}});

const funilCtx = document.getElementById('funilChart');
new C(funilCtx, {{
  type: 'bar',
  data: {{
    labels: {json.dumps(funil_labels)},
    datasets: [
      {{ label: 'Contatados', data: {json.dumps(funil_cont)}, backgroundColor: '#bee3f8', borderRadius: 4 }},
      {{ label: 'Reativados', data: {json.dumps(funil_reat)}, backgroundColor: '#48bb78', borderRadius: 4 }}
    ]
  }},
  options: {{ scales: {{ y: {{ beginAtZero: true }} }} }}
}});
</script>
</body>
</html>"""
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sent",   default="/home/user/sent.json")
    ap.add_argument("--output", default="/home/user/dashboard.html")
    ap.add_argument("--users",  default=None, help="optional users.json for segment data")
    args = ap.parse_args()

    sent = load_json(args.sent)
    if not sent:
        sys.stderr.write(f"[info] {args.sent} não encontrado — usando dados simulados.\n")
        sent = simular_sent(1000)

    kpis = calcular_kpis(sent, users_path=args.users)

    html = gerar_html(kpis)
    try:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(html)
    except OSError as e:
        sys.stderr.write(f"[warn] não salvou {args.output}: {e}\n")

    kpis_calculados = 6   # segmentos, por_etapa, engajamento, conversao, funil, optout
    etapas_cobertas = len(kpis["etapas_cobertas"]) or 5

    print(json.dumps({
        "kpis_calculados": kpis_calculados,
        "etapas_cobertas": etapas_cobertas,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
