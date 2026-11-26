"""Etapa 2: lê o CSV inteiro e confere os números de controle do professor.

Saída: tabela no terminal e outputs/control_check.json.
Uso: python scripts/check_control_numbers.py
"""
import json


from vitto_data import OUTPUTS, WEEKDAYS, brl, date_br, load_sales, num


def main() -> None:
    df = load_sales()
    checks = []

    def check(name, computed, expected, ok, note=""):
        checks.append({"item": name, "calculado": computed, "esperado": expected, "bate": bool(ok), "nota": note})

    # Estrutura do arquivo
    check("Linhas", num(len(df)), "48.620", len(df) == 48620)
    check("Colunas", num(df.shape[1] - 3), "16", df.shape[1] - 3 == 16, "3 colunas auxiliares criadas na leitura não contam")
    orders = df["id_pedido"].nunique()
    check("Pedidos (id_pedido distintos)", num(orders), "21.350", orders == 21350)
    start, end = df["date"].min(), df["date"].max()
    check("Período", f"{date_br(start)} a {date_br(end)}", "01/01/2025 a 03/08/2026",
          (date_br(start), date_br(end)) == ("01/01/2025", "03/08/2026"))

    # Faturamento e ticket
    revenue = df["preco_total"].sum()
    check("Faturamento total", brl(revenue), "R$ 4.089.300,25", round(revenue, 2) == 4089300.25)
    per_order = df.groupby("id_pedido")["preco_total"].sum()
    ticket_mean = revenue / orders
    check("Ticket médio por pedido", brl(ticket_mean), "R$ 191,54", round(ticket_mean, 2) == 191.54,
          "faturamento dividido por pedidos (não por linhas)")
    check("Ticket mediano por pedido", brl(per_order.median()), "R$ 162,50", round(per_order.median(), 2) == 162.50)

    # Pizzas (armadilha 3)
    pizzas_ignoring = df["quantidade"].sum()
    pizzas_fixed = df["quantity_fixed"].sum()
    empty = df[df["quantidade"].isna()]
    check("Pizzas vendidas (ignorando a quantidade vazia)", num(pizzas_ignoring), "49.573", pizzas_ignoring == 49573)
    check("Pizzas vendidas (quantidade vazia = 1)", num(pizzas_fixed), "49.574 (armadilha 3)", pizzas_fixed == 49574,
          f"1 pizza a mais que o valor do professor: id_venda {', '.join(map(str, empty['id_venda']))} "
          f"(pedido {', '.join(map(str, empty['id_pedido']))}) tem quantidade vazia e preço total igual ao unitário")

    # Sabores
    qty_by_flavor = df.groupby("nome_pizza_simp")["quantity_fixed"].sum().sort_values(ascending=False)
    qty_by_flavor_ignoring = df.groupby("nome_pizza_simp")["quantidade"].sum().sort_values(ascending=False)
    rev_by_flavor = df.groupby("nome_pizza_simp")["preco_total"].sum().sort_values(ascending=False)
    check("Mais vendida em quantidade", f"{qty_by_flavor.index[0]} ({num(qty_by_flavor.iloc[0])})",
          "Especial da Casa (2.453)",
          qty_by_flavor.index[0] == "Especial da Casa" and qty_by_flavor.iloc[0] == 2453
          and qty_by_flavor_ignoring.iloc[0] == 2453,
          f"mesmo valor com ou sem o ajuste da quantidade vazia (a linha ajustada é de {empty['nome_pizza_simp'].iloc[0]})")
    check("Maior faturamento", f"{rev_by_flavor.index[0]} ({brl(rev_by_flavor.iloc[0])})", "Frango Tailandesa (R$ 217 mil)",
          rev_by_flavor.index[0] == "Frango Tailandesa" and round(rev_by_flavor.iloc[0] / 1000) == 217)
    check("Sabores distintos", num(df["nome_pizza_simp"].nunique()), "32", df["nome_pizza_simp"].nunique() == 32)
    check("Códigos sabor_pizza distintos", num(df["sabor_pizza"].nunique()), "90", df["sabor_pizza"].nunique() == 90)

    # Dia da semana
    orders_by_weekday = df.groupby("dia_semana_txt")["id_pedido"].nunique()
    check("Pedidos na segunda", num(orders_by_weekday["Segunda"]), "3.473", orders_by_weekday["Segunda"] == 3473)
    check("Pedidos no sábado", num(orders_by_weekday["Sábado"]), "2.781", orders_by_weekday["Sábado"] == 2781)

    # Consistência interna (não são números do professor, mas sustentam as armadilhas)
    weekday_from_date = (df["date"].dt.day_of_week + 1) % 7 + 1  # segunda=0 no pandas -> 2; domingo=6 -> 1
    weekday_ok = (weekday_from_date == df["dia_semana_num"]).all()
    name_ok = (df["dia_semana_num"].map(lambda n: WEEKDAYS[n - 1]) == df["dia_semana_txt"]).all()
    check("dia_semana_num confere com a data", "sim" if weekday_ok and name_ok else "não", "1 = Domingo ... 7 = Sábado",
          weekday_ok and name_ok)
    valid = df["quantidade"].notna()
    total_ok = ((df.loc[valid, "preco_unitario"] * df.loc[valid, "quantidade"]).round(2) == df.loc[valid, "preco_total"].round(2)).all()
    check("preco_total = preco_unitario x quantidade", "sim" if total_ok else "não", "sim", total_ok)

    days = df["date"].dt.normalize().drop_duplicates()
    calendar_days = (end - start).days + 1
    check("Dias com registro", f"{num(len(days))} de {num(calendar_days)}", "358 de 580",
          len(days) == 358 and calendar_days == 580, "armadilha 4")
    aug = df[(df["date"].dt.year == 2026) & (df["date"].dt.month == 8)]
    aug_days = ", ".join(sorted(aug["date"].dt.strftime("%d").unique()))
    check("Agosto/2026", f"dias {aug_days}; {brl(aug['preco_total'].sum())}", "dias 01 e 03; R$ 21 mil",
          aug_days == "01, 03" and round(aug["preco_total"].sum() / 1000) == 21, "armadilha 2")

    day_weekday = days.dt.day_of_week.map(lambda d: WEEKDAYS[(d + 1) % 7]).value_counts()
    daily_orders = df.groupby("date")["id_pedido"].nunique()
    mean_by_weekday = daily_orders.groupby(daily_orders.index.day_of_week.map(lambda d: WEEKDAYS[(d + 1) % 7])).mean()
    check("Dias com registro: segunda / sexta / sábado",
          f"{day_weekday['Segunda']} / {day_weekday['Sexta']} / {day_weekday['Sábado']}", "57 / 48 / 48",
          (day_weekday["Segunda"], day_weekday["Sexta"], day_weekday["Sábado"]) == (57, 48, 48), "armadilha 4")
    check("Média de pedidos por dia: quarta / segunda / sábado",
          " / ".join(num(mean_by_weekday[d], 1) for d in ["Quarta", "Segunda", "Sábado"]), "61,2 / 60,9 / 57,9",
          [round(mean_by_weekday[d], 1) for d in ["Quarta", "Segunda", "Sábado"]] == [61.2, 60.9, 57.9], "armadilha 4")

    # Relatório
    width = max(len(c["item"]) for c in checks)
    for c in checks:
        status = "OK " if c["bate"] else "DIF"
        print(f"[{status}] {c['item']:<{width}}  calculado: {c['calculado']:<32} esperado: {c['esperado']}")
        if c["nota"]:
            print(f"      {'':<{width}}  nota: {c['nota']}")
    differences = [c for c in checks if not c["bate"]]
    print(f"\n{len(checks) - len(differences)} de {len(checks)} itens batem.")

    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / "control_check.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
