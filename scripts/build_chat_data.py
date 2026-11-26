"""Etapa 5: prepara os dados do chat a partir de outputs/.

Saídas:
- outputs/chat_context.json: tabelas resumidas que a função api/chat.js envia à IA como contexto.
  A IA deve responder números só a partir delas.
- outputs/chat_examples.json: perguntas e respostas de exemplo do modo demonstração (GitHub Pages),
  escritas por código com os mesmos números do relatório.

Uso: python scripts/build_chat_data.py
"""
import json

from vitto_data import OUTPUTS, brl, num


def pct(v, d=1):
    return f"{num(v, d)}%"


def build_context(a, f):
    s, h = a["summary"], a["highlights"]
    rev, orders = f["revenue_per_day"], f["orders_per_day"]
    return {
        "sobre": "Pizzaria do Vitto (fictícia). Vendas registradas de 01/01/2025 a 03/08/2026. Valores em reais. "
                 "Pedidos = códigos de pedido distintos. Médias 'por dia' usam só os dias com registro.",
        "cuidados": [
            f"Só {s['days_with_records']} dos {s['calendar_days']} dias do período têm vendas registradas; o arquivo "
            "não diz se a pizzaria estava fechada nos outros dias.",
            "Agosto/2026 está incompleto (só os dias 01 e 03): não comparar com outros meses nem tratar como queda.",
            f"Pizzas vendidas: {s['pizzas_fixed']} contando a linha de quantidade vazia como 1 pizza; "
            f"{s['pizzas_ignoring_empty']} ignorando essa linha (valor de referência do professor).",
            "O arquivo não tem custos, lucro, clima, promoções, canal de venda nem dados de clientes.",
            "O sabor 'ie Carre Pizza' do arquivo é o Brie Carre, vendido só no tamanho P.",
        ],
        "resumo": {k: s[k] for k in ("orders", "revenue", "ticket_mean", "ticket_median", "pizzas_fixed",
                                     "pizzas_ignoring_empty", "pizzas_per_order_mean", "days_with_records",
                                     "calendar_days", "orders_per_recorded_day", "revenue_per_recorded_day",
                                     "start", "end")},
        "sabores": [{"sabor": x["flavor"], "categoria": x["category"], "tamanhos": x["sizes"], "pizzas": x["quantity"],
                     "faturamento": x["revenue"], "posicao_pizzas": x["rank_quantity"],
                     "posicao_faturamento": x["rank_revenue"], "preco_medio": x["avg_price"]}
                    for x in a["menu"]["flavors"]],
        "categorias": a["menu"]["categories"],
        "tamanhos": a["menu"]["sizes"],
        "dias_da_semana": a["staffing"]["weekday"],
        "horas": a["staffing"]["hourly"],
        "meses": [{k: m[k] for k in ("label", "days_with_records", "orders", "revenue", "pizzas", "orders_per_day",
                                     "revenue_per_day", "incomplete")} for m in a["monthly"]],
        "composicao_pedidos": {k: a["composition"][k] for k in ("pizzas_per_order", "ticket_p25", "ticket_p75",
                                                                  "ticket_max", "max_pizzas_in_order",
                                                                  "big_orders_share_orders",
                                                                  "big_orders_share_revenue")},
        "destaques": h,
        "previsao": {
            "o_que_e": "Previsão da média por dia com registro para ago/2026 a jan/2027. Modelo: "
                       f"{rev['chosen_label']}. Faixa de 80%: o valor real deve cair nela em 8 de cada 10 meses.",
            "erro_no_teste_abr_jul_2026_pct": next(c["mape"] for c in rev["comparison"]
                                                    if c["model"] == rev["chosen_model"]),
            "faturamento_por_dia": [{k: p[k] for k in ("label", "value", "low80", "high80")} for p in rev["forecast"]],
            "pedidos_por_dia": [{k: p[k] for k in ("label", "value", "low80", "high80")} for p in orders["forecast"]],
            "faturamento_por_dia_media": rev["forecast_mean"],
            "margem80_faturamento_por_dia": rev["band80_half_width"],
        },
    }


def build_examples(a, f):
    s, h = a["summary"], a["highlights"]
    flavors = {x["flavor"]: x for x in a["menu"]["flavors"]}
    wd = {w["weekday"]: w for w in a["staffing"]["weekday"]}
    months = {m["label"]: m for m in a["monthly"]}
    sizes = {z["name"]: z for z in a["menu"]["sizes"]}
    rev = f["revenue_per_day"]
    jul = months["jul/2026"]
    aug = months["ago/2026"]
    low = h["low_sellers_three_sizes"]
    return [
        {"q": "Qual é a pizza mais vendida?",
         "a": f"Depende da medida. Em quantidade, a Especial da Casa, com {num(flavors['Especial da Casa']['quantity'])} "
              f"pizzas. Em faturamento, a Frango Tailandesa, com {brl(flavors['Frango Tailandesa']['revenue'])}. Em "
              f"quantidade, {len(h['quantity_leaders'])} sabores estão quase empatados na liderança, de "
              f"{num(h['quantity_leaders_range'][0])} a {num(h['quantity_leaders_range'][1])} pizzas."},
        {"q": "Qual foi o faturamento total?",
         "a": f"{brl(s['revenue'])} de {s['start']} a {s['end']}, em {num(s['orders'])} pedidos. Atenção: só "
              f"{s['days_with_records']} dos {s['calendar_days']} dias do período têm vendas registradas."},
        {"q": "Qual é o ticket médio?",
         "a": f"O ticket médio por pedido é {brl(s['ticket_mean'])} (faturamento dividido por {num(s['orders'])} "
              f"pedidos). A mediana é {brl(s['ticket_median'])}: metade dos pedidos fica abaixo desse valor."},
        {"q": "Qual é o dia da semana com mais movimento?",
         "a": f"No total, a segunda ({num(wd['Segunda']['orders'])} pedidos), mas há mais segundas registradas "
              f"({wd['Segunda']['days_with_records']}) do que sábados ({wd['Sábado']['days_with_records']}). Na média "
              f"por dia com registro, a quarta fica ligeiramente à frente ({num(wd['Quarta']['orders_per_day'], 1)} "
              f"pedidos) e o sábado é o menor ({num(wd['Sábado']['orders_per_day'], 1)}). A diferença é pequena: "
              f"{pct(h['weekday_spread_pct'])}."},
        {"q": "Quais são os horários de pico?",
         "a": f"12h e 13h ({pct(h['lunch_peak_share'])} dos pedidos) e 17h e 18h ({pct(h['dinner_peak_share'])}). "
              f"Essas quatro horas são as mais movimentadas em todos os dias da semana."},
        {"q": "Quanto a pizzaria vendeu em julho de 2026?",
         "a": f"{brl(jul['revenue'])} em {num(jul['orders'])} pedidos, com {jul['days_with_records']} dias com "
              f"registro. Por dia com registro: {brl(jul['revenue_per_day'])}, o menor valor por dia entre os meses "
              f"completos. O arquivo não traz informações que expliquem essa variação."},
        {"q": "Por que as vendas caíram em agosto de 2026?",
         "a": f"Não é possível dizer que caíram: agosto/2026 está incompleto. O arquivo só tem os dias 01 e 03 "
              f"({brl(aug['revenue'])}, {num(aug['orders'])} pedidos). Por isso esse mês não é comparado com os "
              f"outros."},
        {"q": "Qual a previsão para os próximos meses?",
         "a": f"Para ago/2026 a jan/2027, a previsão é de um nível parecido com o atual: em torno de "
              f"{brl(rev['forecast_mean'])} por dia com registro, com margem de mais ou menos "
              f"{brl(rev['band80_half_width'])} (o valor deve cair nessa faixa em 8 de cada 10 meses). A previsão "
              f"supõe que o padrão atual continua."},
        {"q": "Quais sabores vendem pouco?",
         "a": f"Em quantidade, o último é o Brie Carre ({num(flavors['Brie Carre']['quantity'])} pizzas), que só "
              f"existe no tamanho P. Entre os sabores vendidos em P, M e G, {len(low)} vendem de "
              f"{num(h['low_sellers_range'][0])} a {num(h['low_sellers_range'][1])} pizzas cada: {', '.join(low)}. "
              f"Vender pouco não quer dizer dar prejuízo: o arquivo não tem custos."},
        {"q": "Qual tamanho vende mais?",
         "a": f"O G, em quantidade ({pct(sizes['G']['share_quantity'])} das pizzas) e em faturamento "
              f"({pct(sizes['G']['share_revenue'])}). O GG só existe para a Grega e tem "
              f"{pct(sizes['GG']['share_quantity'])} das pizzas."},
        {"q": "Qual é o lucro da pizzaria?",
         "a": "Não tenho esse dado. O arquivo traz vendas (quantidades e preços), mas não traz custos de "
              "ingredientes, de pessoal ou de entrega, então não é possível calcular o lucro."},
    ]


def main():
    a = json.loads((OUTPUTS / "analysis.json").read_text(encoding="utf-8"))
    f = json.loads((OUTPUTS / "forecast.json").read_text(encoding="utf-8"))
    (OUTPUTS / "chat_context.json").write_text(json.dumps(build_context(a, f), ensure_ascii=False,
                                                          separators=(",", ":")), encoding="utf-8")
    (OUTPUTS / "chat_examples.json").write_text(json.dumps(build_examples(a, f), ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    print("Dados do chat salvos em outputs/chat_context.json e outputs/chat_examples.json")


if __name__ == "__main__":
    main()
