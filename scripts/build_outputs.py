"""Etapa 3: calcula os resultados usados por relatório, slides, dashboard e chat.

Saídas em outputs/:
- analysis.json: resultados resumidos (cardápio, escala, sazonalidade, ticket, composição)
- dashboard_cube.json: tabelas agregadas pequenas para os filtros do dashboard
Uso: python scripts/build_outputs.py
"""
import json

import pandas as pd

from vitto_data import MONTHS_PT, OUTPUTS, SIZES, WEEKDAYS, date_br, load_sales

# Nome de exibição para o sabor cujo nome simplificado veio cortado no CSV ("ie Carre Pizza").
DISPLAY_NAMES = {"ie Carre Pizza": "Brie Carre"}
CATEGORIES = ["Clássica", "Especial", "Frango", "Vegetariana"]
INCOMPLETE_MONTH = "2026-08"


def r4(x):
    return round(float(x), 4)  # 4 casas: o arredondamento para exibição acontece uma vez só


def month_label(period: pd.Period) -> str:
    return f"{MONTHS_PT[period.month - 1]}/{period.year}"


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["flavor"] = df["nome_pizza_simp"].replace(DISPLAY_NAMES)
    df["month"] = df["date"].dt.to_period("M")
    df["weekday"] = df["dia_semana_num"].map(lambda n: WEEKDAYS[n - 1])
    return df


def summary(df: pd.DataFrame) -> dict:
    per_order = df.groupby("id_pedido").agg(pizzas=("quantity_fixed", "sum"), total=("preco_total", "sum"))
    revenue = df["preco_total"].sum()
    orders = df["id_pedido"].nunique()
    days = df["date"].nunique()
    start, end = df["date"].min(), df["date"].max()
    return {
        "rows": int(len(df)),
        "orders": int(orders),
        "revenue": r4(revenue),
        "ticket_mean": r4(revenue / orders),
        "ticket_median": r4(per_order["total"].median()),
        "pizzas_fixed": int(df["quantity_fixed"].sum()),
        "pizzas_ignoring_empty": int(df["quantidade"].sum()),
        "pizzas_per_order_mean": r4(per_order["pizzas"].mean()),
        "pizzas_per_order_median": r4(per_order["pizzas"].median()),
        "items_per_order_mean": r4(len(df) / orders),
        "start": date_br(start),
        "end": date_br(end),
        "days_with_records": int(days),
        "calendar_days": int((end - start).days + 1),
        "flavors": int(df["flavor"].nunique()),
        "flavor_size_codes": int(df["sabor_pizza"].nunique()),
        "orders_per_recorded_day": r4(orders / days),
        "revenue_per_recorded_day": r4(revenue / days),
    }


def menu(df: pd.DataFrame) -> dict:
    total_q = df["quantity_fixed"].sum()
    total_r = df["preco_total"].sum()
    flavors = (
        df.groupby("flavor")
        .agg(category=("categoria", "first"), quantity=("quantity_fixed", "sum"), revenue=("preco_total", "sum"),
             orders=("id_pedido", "nunique"), sizes=("tamanho", lambda s: [z for z in SIZES if z in set(s)]))
        .reset_index()
    )
    flavors["rank_quantity"] = flavors["quantity"].rank(ascending=False, method="min").astype(int)
    flavors["rank_revenue"] = flavors["revenue"].rank(ascending=False, method="min").astype(int)
    flavors = flavors.sort_values("quantity", ascending=False)
    flavor_list = [
        {"flavor": f.flavor, "category": f.category, "quantity": int(f.quantity), "revenue": r4(f.revenue),
         "share_quantity": r4(100 * f.quantity / total_q), "share_revenue": r4(100 * f.revenue / total_r),
         "orders": int(f.orders), "sizes": f.sizes, "avg_price": r4(f.revenue / f.quantity),
         "rank_quantity": int(f.rank_quantity), "rank_revenue": int(f.rank_revenue)}
        for f in flavors.itertuples()
    ]

    def group(col, order):
        g = df.groupby(col).agg(quantity=("quantity_fixed", "sum"), revenue=("preco_total", "sum"),
                                orders=("id_pedido", "nunique"), flavors=("flavor", "nunique"))
        return [{"name": k, "quantity": int(g.at[k, "quantity"]), "revenue": r4(g.at[k, "revenue"]),
                 "share_quantity": r4(100 * g.at[k, "quantity"] / total_q),
                 "share_revenue": r4(100 * g.at[k, "revenue"] / total_r),
                 "orders": int(g.at[k, "orders"]), "flavors": int(g.at[k, "flavors"]),
                 "avg_price": r4(g.at[k, "revenue"] / g.at[k, "quantity"])} for k in order]

    return {"flavors": flavor_list, "categories": group("categoria", CATEGORIES), "sizes": group("tamanho", SIZES)}


def staffing(df: pd.DataFrame) -> dict:
    days = df[["date", "weekday"]].drop_duplicates()
    days_by_weekday = days["weekday"].value_counts()
    weekday = []
    for name in WEEKDAYS:
        part = df[df["weekday"] == name]
        n_days = int(days_by_weekday[name])
        orders = part["id_pedido"].nunique()
        weekday.append({"weekday": name, "days_with_records": n_days, "orders": int(orders),
                        "orders_per_day": r4(orders / n_days), "revenue": r4(part["preco_total"].sum()),
                        "revenue_per_day": r4(part["preco_total"].sum() / n_days),
                        "pizzas": int(part["quantity_fixed"].sum()),
                        "pizzas_per_day": r4(part["quantity_fixed"].sum() / n_days)})

    n_days = df["date"].nunique()
    by_hour = df.groupby("hour").agg(orders=("id_pedido", "nunique"), pizzas=("quantity_fixed", "sum"),
                                     revenue=("preco_total", "sum"))
    total_orders = df["id_pedido"].nunique()
    hourly = [{"hour": int(h), "orders": int(row.orders), "orders_per_day": r4(row.orders / n_days),
               "share_orders": r4(100 * row.orders / total_orders), "pizzas": int(row.pizzas),
               "revenue": r4(row.revenue)} for h, row in by_hour.iterrows()]

    # Mapa de calor: média de pedidos por dia com registro, para cada dia da semana e hora.
    grid = df.groupby(["weekday", "hour"])["id_pedido"].nunique().unstack(fill_value=0)
    hours = sorted(df["hour"].unique())
    heatmap = {"hours": [int(h) for h in hours], "weekdays": WEEKDAYS,
               "orders_per_day": [[r4(grid.at[w, h] / days_by_weekday[w]) if h in grid.columns else 0.0
                                   for h in hours] for w in WEEKDAYS]}
    return {"weekday": weekday, "hourly": hourly, "weekday_hour": heatmap}


def seasonality(df: pd.DataFrame) -> list:
    rows = []
    for period, part in df.groupby("month"):
        days = part["date"].nunique()
        orders = part["id_pedido"].nunique()
        revenue = part["preco_total"].sum()
        rows.append({"month": str(period), "label": month_label(period), "calendar_days": int(period.days_in_month),
                     "days_with_records": int(days), "orders": int(orders), "revenue": r4(revenue),
                     "pizzas": int(part["quantity_fixed"].sum()), "orders_per_day": r4(orders / days),
                     "revenue_per_day": r4(revenue / days), "incomplete": str(period) == INCOMPLETE_MONTH,
                     "recorded_days": sorted(part["date"].dt.day.unique().tolist()) if str(period) == INCOMPLETE_MONTH else None})
    return rows


def composition(df: pd.DataFrame) -> dict:
    per_order = df.groupby("id_pedido").agg(pizzas=("quantity_fixed", "sum"), total=("preco_total", "sum"))
    n = len(per_order)
    buckets = [("1", per_order["pizzas"] == 1), ("2", per_order["pizzas"] == 2), ("3", per_order["pizzas"] == 3),
               ("4", per_order["pizzas"] == 4), ("5 ou mais", per_order["pizzas"] >= 5)]
    pizzas_per_order = [{"pizzas": label, "orders": int(mask.sum()), "share": r4(100 * mask.sum() / n),
                         "ticket_mean": r4(per_order.loc[mask, "total"].mean())} for label, mask in buckets]
    edges = list(range(0, 550, 50)) + [float("inf")]
    labels = ["até 50"] + [f"{a} a {a + 50}" for a in range(50, 500, 50)] + ["acima de 500"]
    cut = pd.cut(per_order["total"], bins=edges, labels=labels, right=True)
    ticket_bins = [{"range": lab, "orders": int((cut == lab).sum()), "share": r4(100 * (cut == lab).sum() / n)}
                   for lab in labels]
    big = per_order[per_order["pizzas"] >= 5]
    return {
        "pizzas_per_order": pizzas_per_order,
        "ticket_bins": ticket_bins,
        "ticket_p25": r4(per_order["total"].quantile(0.25)),
        "ticket_p75": r4(per_order["total"].quantile(0.75)),
        "ticket_max": r4(per_order["total"].max()),
        "max_pizzas_in_order": int(per_order["pizzas"].max()),
        "big_orders": int(len(big)),
        "big_orders_share_orders": r4(100 * len(big) / n),
        "big_orders_share_revenue": r4(100 * big["total"].sum() / per_order["total"].sum()),
        "orders_with_more_than_one_size": int((df.groupby("id_pedido")["tamanho"].nunique() > 1).sum()),
    }


def dashboard_cube(df: pd.DataFrame) -> dict:
    """Tabelas pequenas para o dashboard. Filtros de categoria e tamanho com escolha única ('Todas'/'Todos'),
    o que permite contar pedidos distintos corretamente em cada combinação."""
    cats = ["Todas"] + CATEGORIES
    sizes = ["Todos"] + SIZES
    months = sorted(df["month"].astype(str).unique())
    days_month = df.groupby(df["month"].astype(str))["date"].nunique()
    days_month_weekday = df[["date", "month", "weekday"]].drop_duplicates().groupby(
        [df["month"].astype(str), "weekday"]).size()

    by_month, by_weekday, by_hour = [], [], []
    for c in cats:
        for s in sizes:
            part = df
            if c != "Todas":
                part = part[part["categoria"] == c]
            if s != "Todos":
                part = part[part["tamanho"] == s]
            key = part["month"].astype(str)
            m = part.groupby(key).agg(o=("id_pedido", "nunique"), p=("quantity_fixed", "sum"), r=("preco_total", "sum"))
            for month, row in m.iterrows():
                by_month.append([c, s, month, int(row.o), int(row.p), r4(row.r)])
            w = part.groupby([key, "weekday"]).agg(o=("id_pedido", "nunique"), p=("quantity_fixed", "sum"),
                                                   r=("preco_total", "sum"))
            for (month, wd), row in w.iterrows():
                by_weekday.append([c, s, month, wd, int(row.o), int(row.p), r4(row.r)])
            h = part.groupby([key, "hour"]).agg(o=("id_pedido", "nunique"), p=("quantity_fixed", "sum"),
                                                r=("preco_total", "sum"))
            for (month, hour), row in h.iterrows():
                by_hour.append([c, s, month, int(hour), int(row.o), int(row.p), r4(row.r)])

    fl = df.groupby([df["month"].astype(str), "flavor", "tamanho"]).agg(p=("quantity_fixed", "sum"),
                                                                       r=("preco_total", "sum"))
    flavor_category = df.groupby("flavor")["categoria"].first().to_dict()
    by_flavor = [[month, flavor, size, int(row.p), r4(row.r)] for (month, flavor, size), row in fl.iterrows()]

    return {
        "note": "Cada lista guarda linhas com as colunas indicadas em 'columns'. o = pedidos distintos, "
                "p = pizzas, r = faturamento em reais.",
        "months": [{"month": m, "label": month_label(pd.Period(m)), "days_with_records": int(days_month[m]),
                    "incomplete": m == INCOMPLETE_MONTH} for m in months],
        "days_by_month_weekday": [[m, wd, int(n)] for (m, wd), n in days_month_weekday.items()],
        "categories": CATEGORIES,
        "sizes": SIZES,
        "weekdays": WEEKDAYS,
        "flavor_category": flavor_category,
        "columns": {
            "by_month": ["categoria", "tamanho", "mes", "o", "p", "r"],
            "by_weekday": ["categoria", "tamanho", "mes", "dia_semana", "o", "p", "r"],
            "by_hour": ["categoria", "tamanho", "mes", "hora", "o", "p", "r"],
            "by_flavor": ["mes", "sabor", "tamanho", "p", "r"],
        },
        "by_month": by_month,
        "by_weekday": by_weekday,
        "by_hour": by_hour,
        "by_flavor": by_flavor,
    }


def data_quality(df: pd.DataFrame) -> dict:
    """Particularidades do arquivo encontradas na análise (o CSV não é alterado)."""
    prices = df.groupby("sabor_pizza")["preco_unitario"].nunique()
    multi_price = []
    for code in prices[prices > 1].index:
        part = df[df["sabor_pizza"] == code]
        multi_price.append({"code": code, "flavor": part["flavor"].iloc[0], "size": part["tamanho"].iloc[0],
                            "prices": [{"price": r4(p), "lines": int((part["preco_unitario"] == p).sum()),
                                        "first": date_br(part.loc[part["preco_unitario"] == p, "date"].min()),
                                        "last": date_br(part.loc[part["preco_unitario"] == p, "date"].max())}
                                       for p in sorted(part["preco_unitario"].unique())]})
    sizes = df.groupby("flavor")["tamanho"].unique()
    return {
        "empty_quantity_rows": df.loc[df["quantidade"].isna(), ["id_venda", "id_pedido"]].to_dict("records"),
        "renamed_flavor": {"original": "ie Carre Pizza", "shown_as": "Brie Carre", "full_name_in_csv": "The Brie Carre Pizza"},
        "flavors_not_in_p_m_g": {f: [z for z in SIZES if z in set(s)] for f, s in sizes.items()
                                 if sorted(s) != sorted(["P", "M", "G"])},
        "codes_with_more_than_one_price": multi_price,
        "orders_with_more_than_one_time": int((df.groupby("id_pedido")["hora_pedido"].nunique() > 1).sum()),
        "orders_spanning_two_hours": int((df.groupby("id_pedido")["hour"].nunique() > 1).sum()),
    }


def largest_gap_group(values: list, limit: int = 12) -> int:
    """Quantos itens formam o grupo do topo de uma lista ordenada: o corte fica no maior salto entre
    um item e o seguinte, olhando só os 'limit' primeiros. Evita escolher um número redondo (ex.: 5)
    que separe sabores quase empatados."""
    window = values[:limit]
    gaps = [abs(window[i] - window[i + 1]) for i in range(len(window) - 1)]
    return gaps.index(max(gaps)) + 1


def highlights(df: pd.DataFrame, a: dict) -> dict:
    """Números citados no texto do relatório, slides e chat, calculados a partir das tabelas acima."""
    flavors = a["menu"]["flavors"]
    n_leaders = largest_gap_group([f["quantity"] for f in flavors])
    three_sizes = [f for f in flavors if f["sizes"] == ["P", "M", "G"]]
    low_sorted = sorted(three_sizes, key=lambda f: f["quantity"])
    n_low = largest_gap_group([f["quantity"] for f in low_sorted])
    low_group = low_sorted[:n_low]
    next_after_low = low_sorted[n_low]
    by_revenue = sorted(flavors, key=lambda f: f["revenue"], reverse=True)
    weekday = sorted(a["staffing"]["weekday"], key=lambda w: w["orders_per_day"])
    hourly = {h["hour"]: h for h in a["staffing"]["hourly"]}
    total_orders = a["summary"]["orders"]
    lunch, dinner = (12, 13), (17, 18)
    complete = [m for m in a["monthly"] if not m["incomplete"]]
    rev_day = pd.Series([m["revenue_per_day"] for m in complete], index=[m["label"] for m in complete])
    totals = pd.Series([m["revenue"] for m in complete])
    days = pd.Series([m["days_with_records"] for m in complete])
    sizes = {s["name"]: s for s in a["menu"]["sizes"]}
    open_hours = [h for h in hourly if hourly[h]["orders"] >= 100]
    hm = a["staffing"]["weekday_hour"]
    top4_by_weekday = {w: sorted(h for _, h in sorted(zip(row, hm["hours"]), reverse=True)[:4])
                       for w, row in zip(hm["weekdays"], hm["orders_per_day"])}
    peak_hours = sorted(lunch + dinner)
    return {
        "top4_hours_by_weekday": top4_by_weekday,
        "peak_hours_same_every_weekday": all(v == peak_hours for v in top4_by_weekday.values()),
        "quantity_leaders": [f["flavor"] for f in flavors[:n_leaders]],
        "quantity_leaders_share": r4(sum(f["share_quantity"] for f in flavors[:n_leaders])),
        "quantity_leaders_range": [flavors[n_leaders - 1]["quantity"], flavors[0]["quantity"]],
        "quantity_next_after_leaders": {"flavor": flavors[n_leaders]["flavor"],
                                        "quantity": flavors[n_leaders]["quantity"]},
        "top5_revenue": [f["flavor"] for f in by_revenue[:5]],
        "top5_revenue_share": r4(sum(f["share_revenue"] for f in by_revenue[:5])),
        "low_sellers_three_sizes": [f["flavor"] for f in low_group],
        "low_sellers_range": [low_group[0]["quantity"], low_group[-1]["quantity"]],
        "low_sellers_share_each_max": r4(max(f["share_quantity"] for f in low_group)),
        "next_after_low_sellers": {"flavor": next_after_low["flavor"], "quantity": next_after_low["quantity"]},
        "bottom5_revenue": [f["flavor"] for f in by_revenue[-5:]],
        "highest_avg_price_flavor": max(flavors, key=lambda f: f["avg_price"])["flavor"],
        "weekday_lowest": weekday[0]["weekday"],
        "weekday_highest": weekday[-1]["weekday"],
        "weekday_spread_orders_per_day": r4(weekday[-1]["orders_per_day"] - weekday[0]["orders_per_day"]),
        "weekday_spread_pct": r4(100 * (weekday[-1]["orders_per_day"] / weekday[0]["orders_per_day"] - 1)),
        "lunch_peak_hours": list(lunch),
        "dinner_peak_hours": list(dinner),
        "lunch_peak_share": r4(100 * sum(hourly[h]["orders"] for h in lunch) / total_orders),
        "dinner_peak_share": r4(100 * sum(hourly[h]["orders"] for h in dinner) / total_orders),
        "four_peak_hours_share": r4(100 * sum(hourly[h]["orders"] for h in lunch + dinner) / total_orders),
        "peak_hours_orders_per_hour_range": [
            r4(min(row[hm["hours"].index(h)] for row in hm["orders_per_day"] for h in peak_hours)),
            r4(max(row[hm["hours"].index(h)] for row in hm["orders_per_day"] for h in peak_hours))],
        "busiest_hour": max(hourly, key=lambda h: hourly[h]["orders"]),
        "hours_with_100_orders_or_more": [min(open_hours), max(open_hours)],
        "rare_hours": {str(h): hourly[h]["orders"] for h in hourly if hourly[h]["orders"] < 100},
        "monthly_revenue_per_day_mean": r4(rev_day.mean()),
        "monthly_revenue_per_day_min": {"month": rev_day.idxmin(), "value": r4(rev_day.min())},
        "monthly_revenue_per_day_max": {"month": rev_day.idxmax(), "value": r4(rev_day.max())},
        "monthly_revenue_per_day_cv_pct": r4(100 * rev_day.std() / rev_day.mean()),
        "monthly_total_min": {"month": complete[int(totals.idxmin())]["label"], "value": r4(totals.min())},
        "monthly_total_max": {"month": complete[int(totals.idxmax())]["label"], "value": r4(totals.max())},
        "corr_month_total_vs_days": r4(totals.corr(days)),
        "days_per_complete_month_min": int(days.min()),
        "days_per_complete_month_max": int(days.max()),
        "size_g_share_quantity": sizes["G"]["share_quantity"],
        "size_g_share_revenue": sizes["G"]["share_revenue"],
        "gg_only_flavor": df.loc[df["tamanho"] == "GG", "flavor"].unique().tolist(),
        "one_pizza_orders_share": a["composition"]["pizzas_per_order"][0]["share"],
        "mixed_sizes_orders_share": r4(100 * a["composition"]["orders_with_more_than_one_size"] / total_orders),
        "up_to_two_pizzas_share": r4(sum(p["share"] for p in a["composition"]["pizzas_per_order"][:2])),
    }


def main() -> None:
    df = prepare(load_sales())
    analysis = {
        "source": "data/dados_do_vitto.csv",
        "notes": {
            "quantity": "A linha id_venda 5 (pedido 2) tem quantidade vazia; como o preço total é igual ao unitário, "
                        "conta como 1 pizza. Total com ajuste: pizzas_fixed; sem a linha: pizzas_ignoring_empty.",
            "brie_carre": "O nome simplificado 'ie Carre Pizza' veio cortado no CSV; aparece como 'Brie Carre'. "
                          "Esse sabor só é vendido no tamanho P.",
            "incomplete_month": "Agosto/2026 só tem os dias 01 e 03 e fica fora de comparações e da previsão.",
            "missing_days": "Só há registros em parte dos dias; médias por dia usam apenas dias com registro.",
        },
        "summary": summary(df),
        "menu": menu(df),
        "staffing": staffing(df),
        "monthly": seasonality(df),
        "composition": composition(df),
        "data_quality": data_quality(df),
    }
    analysis["highlights"] = highlights(df, analysis)
    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / "analysis.json").write_text(json.dumps(analysis, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUTPUTS / "dashboard_cube.json").write_text(
        json.dumps(dashboard_cube(df), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Resultados salvos em outputs/analysis.json e outputs/dashboard_cube.json")


if __name__ == "__main__":
    main()
