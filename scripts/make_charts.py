"""Etapa 3: desenha os gráficos do relatório (também usados nos slides) a partir de outputs/.

Princípios aplicados (docs/design_principles.md): cinza para contexto e um único azul de destaque; barras
horizontais ordenadas para categorias e ordem natural quando existe; barras começando no zero; sem borda, sem
grade forte e sem legenda separada (rótulos ao lado dos dados); sem pizza, 3D ou segundo eixo vertical;
previsão em linha tracejada sobre fundo sombreado, com faixa de incerteza. Os títulos de ação ficam no texto
da página (relatório e slides), acima de cada gráfico.

Saída: report/charts/*.svg
Uso: python scripts/make_charts.py
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from vitto_data import OUTPUTS, ROOT, num  # noqa: E402

CHARTS = ROOT / "report" / "charts"
ACCENT = "#1f5f9e"
ACCENT_LIGHT = "#c9d9ea"
CONTEXT = "#b0b0b0"
DARK = "#555555"
TEXT = "#222222"
MUTED = "#666666"
WARN = "#9a5b00"

plt.rcParams.update({
    "font.family": "Arial",
    "font.size": 10,
    "svg.fonttype": "none",       # texto continua texto no SVG (nítido e pesquisável)
    "axes.edgecolor": CONTEXT,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.titlecolor": DARK,
    "axes.titlelocation": "left",
    "figure.dpi": 100,
})


def brl_short(value: float) -> str:
    return f"R$ {num(value / 1000, 1)} mil"


def clean(ax, keep_x=False, keep_y=False):
    """Tira o que é saturação: eixos que não ajudam, marcas e bordas."""
    if not keep_x:
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
    if not keep_y:
        ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / f"{name}.svg", bbox_inches="tight", transparent=False, facecolor="white")
    plt.close(fig)


def hbar_panel(ax, labels, values, colors, fmt, title):
    y = np.arange(len(labels))[::-1]  # primeiro item em cima (sem inverter o eixo, que é compartilhado)
    ax.barh(y, values, color=colors, height=0.7)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, max(values) * 1.28)
    for yi, v, c in zip(y, values, colors):
        ax.text(v + max(values) * 0.015, yi, fmt(v), va="center", fontsize=8.5,
                color=ACCENT if c == ACCENT else MUTED, fontweight="bold" if c == ACCENT else "normal")
    ax.set_title(title)
    clean(ax)


def flavors_chart(a):
    flavors = a["menu"]["flavors"]
    top_q = set(a["highlights"]["quantity_leaders"])
    top_r = set(a["highlights"]["top5_revenue"])

    def label(f):
        sizes = f["sizes"]
        if sizes == ["P", "M", "G"]:
            return f["flavor"]
        if len(sizes) == 1:
            return f"{f['flavor']} (só {sizes[0]})"
        return f"{f['flavor']} ({', '.join(sizes)})"

    draw_flavor_panels(flavors, [label(f) for f in flavors], top_q, top_r, (8, 8.6), "flavors",
                       f"Em azul: à esquerda, os {len(top_q)} líderes em quantidade (o seguinte vende bem menos); à "
                       "direita, os 5 maiores em faturamento. Ordem: pizzas vendidas. Entre parênteses, os sabores "
                       "que não são vendidos nos tamanhos P, M e G.")
    # Versão curta para os slides: só os 10 mais vendidos em quantidade.
    draw_flavor_panels(flavors[:10], [label(f) for f in flavors[:10]], top_q, top_r, (8, 3.4), "flavors_top10",
                       f"Os 10 sabores mais vendidos em quantidade. Em azul: os {len(top_q)} líderes em quantidade e "
                       "os 5 maiores em faturamento.")


def draw_flavor_panels(flavors, labels, top_q, top_r, size, name, note):
    fig, (left, right) = plt.subplots(1, 2, figsize=size, sharey=True, gridspec_kw={"wspace": 0.08})
    hbar_panel(left, labels, [f["quantity"] for f in flavors],
               [ACCENT if f["flavor"] in top_q else CONTEXT for f in flavors], lambda v: num(v),
               "Pizzas vendidas")
    hbar_panel(right, labels, [f["revenue"] for f in flavors],
               [ACCENT if f["flavor"] in top_r else CONTEXT for f in flavors], brl_short, "Faturamento")
    right.tick_params(labelleft=False)
    fig.text(0.0, -0.01 if size[1] > 5 else -0.06, note, fontsize=8, color=MUTED)
    save(fig, name)


def share_panels(a, key, order, highlight, name):
    groups = {g["name"]: g for g in a["menu"][key]}
    labels = order
    fig, axes = plt.subplots(1, 3, figsize=(8, 0.42 * len(labels) + 0.8), sharey=True,
                             gridspec_kw={"wspace": 0.15})
    colors = [ACCENT if n == highlight else CONTEXT for n in labels]
    hbar_panel(axes[0], labels, [groups[n]["share_quantity"] for n in labels], colors,
               lambda v: f"{num(v, 1)}%", "% das pizzas")
    hbar_panel(axes[1], labels, [groups[n]["share_revenue"] for n in labels], colors,
               lambda v: f"{num(v, 1)}%", "% do faturamento")
    hbar_panel(axes[2], labels, [groups[n]["avg_price"] for n in labels], colors,
               lambda v: f"R$ {num(v, 2)}", "Preço médio por pizza")
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)
    save(fig, name)


def weekday_chart(a):
    rows = a["staffing"]["weekday"]
    labels = [f"{w['weekday']} ({w['days_with_records']} dias)" for w in rows]
    fig, (left, right) = plt.subplots(1, 2, figsize=(8, 3.2), sharey=True, gridspec_kw={"wspace": 0.1})
    hbar_panel(left, labels, [w["orders"] for w in rows], [CONTEXT] * 7, lambda v: num(v),
               "Total de pedidos no período")
    hbar_panel(right, labels, [w["orders_per_day"] for w in rows], [DARK] * 7, lambda v: num(v, 1),
               "Média de pedidos por dia com registro")
    right.tick_params(labelleft=False)
    fig.text(0.0, -0.04, "Entre parênteses: quantos dias daquele dia da semana têm vendas registradas no arquivo.",
             fontsize=8, color=MUTED)
    save(fig, "weekday")


def hourly_chart(a):
    rows = [h for h in a["staffing"]["hourly"] if str(h["hour"]) not in a["highlights"]["rare_hours"]]
    peaks = set(a["highlights"]["lunch_peak_hours"] + a["highlights"]["dinner_peak_hours"])
    hours = [h["hour"] for h in rows]
    values = [h["orders_per_day"] for h in rows]
    colors = [ACCENT if h in peaks else CONTEXT for h in hours]
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.bar(range(len(hours)), values, color=colors, width=0.7)
    ax.set_xticks(range(len(hours)), [f"{h}h" for h in hours])
    for i, (h, v) in enumerate(zip(hours, values)):
        ax.text(i, v + 0.15, num(v, 1), ha="center", fontsize=8.5,
                color=ACCENT if h in peaks else MUTED, fontweight="bold" if h in peaks else "normal")
    ax.set_ylim(0, max(values) * 1.15)
    ax.set_title("Média de pedidos por dia com registro, por hora do dia")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    rare = ", ".join(f"{h}h ({n})" for h, n in a["highlights"]["rare_hours"].items())
    fig.text(0.0, -0.06, f"Hora em que o pedido foi registrado. Fora do gráfico, por terem muito poucos pedidos no "
             f"período inteiro: {rare}.", fontsize=8, color=MUTED)
    save(fig, "hourly")


def heatmap_chart(a):
    hm = a["staffing"]["weekday_hour"]
    rare = {int(h) for h in a["highlights"]["rare_hours"]}
    cols = [i for i, h in enumerate(hm["hours"]) if h not in rare]
    hours = [hm["hours"][i] for i in cols]
    data = np.array([[row[i] for i in cols] for row in hm["orders_per_day"]])
    cmap = LinearSegmentedColormap.from_list("accent", ["#ffffff", ACCENT])
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.imshow(data, cmap=cmap, aspect="auto", vmin=0, vmax=data.max())
    ax.set_xticks(range(len(hours)), [f"{h}h" for h in hours])
    ax.set_yticks(range(7), hm["weekdays"])
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            ax.text(j, i, num(v, 1), ha="center", va="center", fontsize=7.5,
                    color="white" if v > data.max() * 0.6 else TEXT)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)
    fig.text(0.0, -0.04, "Média de pedidos por dia com registro, em cada dia da semana e hora. Quanto mais escuro, "
             "mais pedidos.", fontsize=8, color=MUTED)
    save(fig, "weekday_hour")


def draw_revenue_per_day(ax, a, mean_label_x, fontsize=8):
    """Linha do faturamento por dia com registro nos meses completos, com a média e o mês mínimo e máximo."""
    complete = [m for m in a["monthly"] if not m["incomplete"]]
    xc = np.arange(len(complete))
    per_day = [m["revenue_per_day"] for m in complete]
    ax.plot(xc, per_day, color=ACCENT, linewidth=2)
    mean = a["highlights"]["monthly_revenue_per_day_mean"]
    ax.axhline(mean, color=CONTEXT, linewidth=0.8, linestyle=(0, (3, 3)))
    ax.text(mean_label_x, mean, f"média:\nR$ {num(mean / 1000, 1)} mil", fontsize=fontsize, color=MUTED,
            va="center")
    for key in ("monthly_revenue_per_day_min", "monthly_revenue_per_day_max"):
        point = a["highlights"][key]
        i = [m["label"] for m in complete].index(point["month"])
        ax.plot(xc[i], per_day[i], "o", color=ACCENT, markersize=4)
        is_max = key.endswith("max")
        ax.text(xc[i] + (0 if is_max else 0.3), per_day[i] + (90 if is_max else 0),
                f"R$ {num(per_day[i] / 1000, 1)} mil", ha="center" if is_max else "left",
                va="bottom" if is_max else "center", fontsize=fontsize, color=ACCENT, fontweight="bold")
    ax.set_ylim(9000, 13000)
    ax.set_title("Faturamento por dia com registro (agosto/2026 fora)")
    ax.set_yticks([9000, 11000, 13000], ["R$ 9 mil", "R$ 11 mil", "R$ 13 mil"])
    ax.tick_params(length=0)
    ax.text(xc[-1], 9150, "O eixo começa em R$ 9 mil para mostrar a variação.", fontsize=fontsize - 0.5,
            color=MUTED, ha="right")
    return complete


def revenue_per_day_chart(a):
    """Versão para os slides: só a linha por dia com registro, o recado do slide, em tamanho legível."""
    fig, ax = plt.subplots(figsize=(8, 3.4))
    complete = draw_revenue_per_day(ax, a, len(a["monthly"]) - 0.6, fontsize=9)
    ax.set_xticks(range(len(complete)), [m["label"].replace("/20", "\n") for m in complete], fontsize=8.5)
    ax.set_xlim(-0.5, len(complete) + 1.2)
    ax.spines["bottom"].set_color(CONTEXT)
    save(fig, "revenue_per_day")


def monthly_chart(a):
    months = a["monthly"]
    x = np.arange(len(months))
    labels = [m["label"].replace("/20", "\n") for m in months]
    incomplete = [m["incomplete"] for m in months]
    fig, (top, mid, bottom) = plt.subplots(3, 1, figsize=(8, 6.2), sharex=True,
                                           gridspec_kw={"height_ratios": [3, 3, 1.3], "hspace": 0.4})
    totals = [m["revenue"] for m in months]
    top.bar(x, totals, color=[WARN if inc else CONTEXT for inc in incomplete], width=0.7)
    top.set_title("Faturamento total do mês (R$ mil)")
    for xi, v, inc in zip(x, totals, incomplete):
        top.text(xi, v + 3000, num(v / 1000, 0), ha="center", fontsize=7.5, color=WARN if inc else MUTED)
    top.text(x[-1] + 0.6, totals[-1], "incompleto:\nsó os dias\n01 e 03", fontsize=8, color=WARN, va="bottom")
    top.set_ylim(0, max(totals) * 1.15)
    top.set_xlim(-0.6, len(months) + 1.6)  # espaço à direita para as anotações
    clean(top)
    top.set_yticks([])

    draw_revenue_per_day(mid, a, x[-1] + 0.6)
    mid.spines["bottom"].set_visible(False)

    days = [m["days_with_records"] for m in months]
    bottom.bar(x, days, color=[WARN if inc else CONTEXT for inc in incomplete], width=0.7)
    for xi, v, inc in zip(x, days, incomplete):
        bottom.text(xi, v + 0.8, str(v), ha="center", fontsize=7.5, color=WARN if inc else MUTED)
    bottom.set_ylim(0, 26)
    bottom.set_title("Dias com registro no mês")
    bottom.set_xticks(x, labels, fontsize=7.5)
    bottom.spines["left"].set_visible(False)
    bottom.set_yticks([])
    bottom.tick_params(length=0)
    save(fig, "monthly")


def composition_chart(a):
    comp = a["composition"]
    s = a["summary"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(8, 3.2), gridspec_kw={"width_ratios": [1, 2], "wspace": 0.3})
    ppo = comp["pizzas_per_order"]
    left.bar(range(len(ppo)), [p["share"] for p in ppo], color=[ACCENT, ACCENT, CONTEXT, CONTEXT, CONTEXT], width=0.7)
    left.set_xticks(range(len(ppo)), [p["pizzas"].replace(" ou mais", "+") for p in ppo])
    for i, p in enumerate(ppo):
        left.text(i, p["share"] + 0.8, f"{num(p['share'], 0)}%", ha="center", fontsize=8.5,
                  color=ACCENT if i < 2 else MUTED, fontweight="bold" if i < 2 else "normal")
    left.set_title("Pizzas no pedido (% dos pedidos)")
    left.set_ylim(0, 45)
    clean(left, keep_x=True)
    left.set_yticks([])
    left.spines["bottom"].set_color(CONTEXT)

    # Eixo em reais de verdade: cada faixa de R$ 50 fica no seu lugar, e as linhas da mediana e da média ficam
    # exatamente no valor delas. A última faixa (acima de R$ 500) fica separada, à direita.
    bins = comp["ticket_bins"]
    shares = [b["share"] for b in bins]
    centers = [25 + 50 * i for i in range(len(bins) - 1)] + [565]
    right.bar(centers, shares, color=CONTEXT, width=44)
    right.set_xticks([0, 100, 200, 300, 400, 500, 565], ["0", "100", "200", "300", "400", "500", "acima\nde 500"],
                     fontsize=8)
    right.set_xlim(-10, 595)
    right.set_title("Valor do pedido em R$ (% dos pedidos)")
    clean(right, keep_x=True)
    right.set_yticks([])
    right.spines["bottom"].set_color(CONTEXT)
    top_value = max(shares)
    label_y = top_value * 1.22
    for value, text, side in ((s["ticket_median"], "mediana", "right"), (s["ticket_mean"], "média", "left")):
        right.vlines(value, 0, label_y * 1.12, color=ACCENT, linewidth=1.2)
        right.text(value + (-6 if side == "right" else 6), label_y, f"{text}\nR$ {num(value, 2)}", ha=side,
                   color=ACCENT, fontsize=8.5, fontweight="bold")
    right.set_ylim(0, top_value * 1.5)
    save(fig, "composition")


def forecast_chart(f):
    rev = f["revenue_per_day"]
    hist = rev["history"]
    fc = rev["forecast"]
    xh = np.arange(len(hist))
    xf = np.arange(len(hist), len(hist) + len(fc))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.axvspan(xf[0] - 0.5, xf[-1] + 0.5, color="#f1f1f1", zorder=0)
    ax.fill_between(xf, [p["low95"] for p in fc], [p["high95"] for p in fc], color=ACCENT_LIGHT, alpha=0.45,
                    linewidth=0)
    ax.fill_between(xf, [p["low80"] for p in fc], [p["high80"] for p in fc], color=ACCENT_LIGHT, linewidth=0)
    ax.plot(xh, [p["value"] for p in hist], color=DARK, linewidth=2)
    ax.plot([xh[-1], xf[0]], [hist[-1]["value"], fc[0]["value"]], color=ACCENT, linewidth=1.5, linestyle="--")
    ax.plot(xf, [p["value"] for p in fc], color=ACCENT, linewidth=1.5, linestyle="--", marker="o", markersize=3)
    for xi, p in zip(xf, fc):
        ax.text(xi, p["high95"] + 90, num(p["value"] / 1000, 1), ha="center", fontsize=8, color=ACCENT,
                fontweight="bold")
    ax.text(xh[-1], hist[-1]["value"] - 330, f"R$ {num(hist[-1]['value'] / 1000, 1)} mil", ha="center",
            fontsize=8, color=DARK, fontweight="bold")
    ax.text(xh[0], 13650, "REAL", fontsize=8.5, color=DARK, fontweight="bold")
    ax.text(xf[0] - 0.3, 13650, "PREVISÃO (R$ mil por dia)", fontsize=8.5, color=ACCENT, fontweight="bold")
    labels = [p["label"].replace("/20", "/") for p in hist + fc]
    ax.set_xticks(np.arange(0, len(labels), 2), labels[::2], fontsize=7.5)
    ax.set_xlim(-0.6, len(labels) - 0.4)
    ax.set_ylim(8500, 14000)
    ax.set_yticks([9000, 10000, 11000, 12000, 13000], ["R$ 9 mil", "R$ 10 mil", "R$ 11 mil", "R$ 12 mil",
                                                       "R$ 13 mil"])
    ax.tick_params(length=0)
    fig.text(0.0, -0.05, "Faturamento por dia com registro. Faixa azul escura: 80% de chance; faixa clara: 95%, "
             "considerando os erros que o modelo cometeu nos testes. Eixo começa em R$ 8,5 mil.",
             fontsize=8, color=MUTED)
    save(fig, "forecast")


def validation_chart(f):
    rev = f["revenue_per_day"]
    chosen = next(c for c in rev["comparison"] if c["model"] == rev["chosen_model"])
    months = rev["test_months"]
    x = np.arange(len(months))
    fig, ax = plt.subplots(figsize=(5, 2.6))
    ax.plot(x, rev["test_actual"], color=DARK, linewidth=2, marker="o", markersize=4)
    ax.plot(x, chosen["test_predictions"], color=ACCENT, linewidth=1.5, linestyle="--", marker="o", markersize=3)
    ax.text(x[-1] + 0.1, rev["test_actual"][-1], "real", color=DARK, fontsize=8.5, va="center", fontweight="bold")
    ax.text(x[-1] + 0.1, chosen["test_predictions"][-1], "previsto", color=ACCENT, fontsize=8.5, va="center",
            fontweight="bold")
    ax.set_xticks(x, months)
    ax.set_xlim(-0.3, len(months) - 0.2)
    ax.set_ylim(9500, 13000)
    ax.set_yticks([10000, 11000, 12000, 13000], ["R$ 10 mil", "R$ 11 mil", "R$ 12 mil", "R$ 13 mil"])
    ax.tick_params(length=0)
    save(fig, "forecast_validation")


def main():
    a = json.loads((OUTPUTS / "analysis.json").read_text(encoding="utf-8"))
    f = json.loads((OUTPUTS / "forecast.json").read_text(encoding="utf-8"))
    flavors_chart(a)
    share_panels(a, "categories", [c["name"] for c in sorted(a["menu"]["categories"],
                                                              key=lambda c: -c["share_quantity"])],
                 "Clássica", "categories")
    share_panels(a, "sizes", ["P", "M", "G", "GG"], "G", "sizes")
    weekday_chart(a)
    hourly_chart(a)
    heatmap_chart(a)
    monthly_chart(a)
    revenue_per_day_chart(a)
    composition_chart(a)
    forecast_chart(f)
    validation_chart(f)
    print(f"Gráficos salvos em {CHARTS}")


if __name__ == "__main__":
    main()
