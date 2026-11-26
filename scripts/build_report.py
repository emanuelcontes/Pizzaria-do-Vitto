"""Etapa 3: monta o relatório (report/index.html) e o PDF para baixar a partir de outputs/.

Todos os números do texto vêm de outputs/analysis.json, outputs/forecast.json e outputs/control_check.json
(guardados com 4 casas e arredondados uma única vez, na exibição).
O PDF é gerado pelo Microsoft Edge em modo sem janela (headless), imprimindo a própria página.

Uso: python scripts/build_report.py
"""
import json
import subprocess
from pathlib import Path

from vitto_data import OUTPUTS, ROOT, brl, num

REPORT_DIR = ROOT / "report"
PDF_NAME = "relatorio_pizzaria_vitto.pdf"
EDGE_PATHS = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
              Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]
NAV_ITEMS = [("index.html", "Início"), ("report/index.html", "Relatório"), ("slides/index.html", "Slides"),
             ("dashboard/index.html", "Dashboard"), ("wiki/index.html", "Wiki"), ("index.html#guia", "Guia do projeto")]


def nav_html(current: str) -> str:
    """Cabeçalho com o menu, para páginas que ficam uma pasta abaixo da raiz do site."""
    items = "".join(f'<li><a href="../{href}"{" aria-current=\"page\"" if href == current else ""}>{label}</a></li>'
                    for href, label in NAV_ITEMS)
    return f"""<header class="site-header">
    <div class="wrap">
      <a class="brand" href="../index.html">Pizzaria do Vitto</a>
      <nav aria-label="Menu principal"><ul class="menu">{items}</ul></nav>
    </div>
  </header>"""


def pct(value, decimals=1):
    return f"{num(value, decimals)}%"


def table(headers, rows, numeric_from=1, highlight_rows=()):
    head = "".join(f'<th class="num">{h}</th>' if i >= numeric_from else f"<th>{h}</th>"
                   for i, h in enumerate(headers))
    body = []
    for r, row in enumerate(rows):
        cls = ' class="flag"' if r in highlight_rows else ""
        cells = "".join(f'<td class="num">{c}</td>' if i >= numeric_from else f"<td>{c}</td>"
                        for i, c in enumerate(row))
        body.append(f"<tr{cls}>{cells}</tr>")
    return f'<div class="table-scroll"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def figure(name, alt, css_class=""):
    cls = f' class="{css_class}"' if css_class else ""
    return f'<figure{cls}><img src="charts/{name}.svg" alt="{alt}" loading="lazy"></figure>'


def names(items):
    return ", ".join(items[:-1]) + " e " + items[-1]


def build_html(a, f, checks):
    s, h, menu, st, comp, q = a["summary"], a["highlights"], a["menu"], a["staffing"], a["composition"], a["data_quality"]
    flavors = {x["flavor"]: x for x in menu["flavors"]}
    cats = {c["name"]: c for c in menu["categories"]}
    sizes = {z["name"]: z for z in menu["sizes"]}
    wd = {w["weekday"]: w for w in st["weekday"]}
    hourly = {x["hour"]: x for x in st["hourly"]}
    rev, orders_fc = f["revenue_per_day"], f["orders_per_day"]
    chosen = next(c for c in rev["comparison"] if c["model"] == rev["chosen_model"])
    lowest = rev["comparison"][0]
    mean_model = next(c for c in rev["comparison"] if c["model"] == "historical_mean")
    pep = flavors["Pepperoni"]
    big = comp["pizzas_per_order"][-1]
    leaders = h["quantity_leaders"]
    low = h["low_sellers_three_sizes"]
    brie = flavors["Brie Carre"]
    gg_flavor = h["gg_only_flavor"][0]
    grega_prices = next(c for c in q["codes_with_more_than_one_price"] if c["code"] == "grega_gg")["prices"]
    complete_months = [m for m in a["monthly"] if not m["incomplete"]]
    aug = next(m for m in a["monthly"] if m["incomplete"])
    checks_ok = sum(c["bate"] for c in checks)
    empty = q["empty_quantity_rows"][0]

    kpis = [
        ("Faturamento", brl(s["revenue"]), f"{s['start']} a {s['end']}"),
        ("Pedidos", num(s["orders"]), f"{num(s['orders_per_recorded_day'], 1)} por dia com registro"),
        ("Ticket médio", brl(s["ticket_mean"]), f"mediana: {brl(s['ticket_median'])}"),
        ("Pizzas vendidas", num(s["pizzas_fixed"]), f"{num(s['pizzas_ignoring_empty'])} sem a linha de quantidade vazia"),
        ("Dias com registro", f"{s['days_with_records']} de {s['calendar_days']}", "dias do período com vendas no arquivo"),
    ]
    kpi_html = "".join(f'<div class="kpi"><span class="kpi-label">{k}</span><span class="kpi-value">{v}</span>'
                       f'<span class="kpi-note">{n}</span></div>' for k, v, n in kpis)

    flavor_rows = [[x["flavor"], x["category"], ", ".join(x["sizes"]), num(x["quantity"]), str(x["rank_quantity"]),
                    brl(x["revenue"]), str(x["rank_revenue"]), brl(x["avg_price"])] for x in menu["flavors"]]
    weekday_rows = [[w["weekday"], str(w["days_with_records"]), num(w["orders"]), num(w["orders_per_day"], 1),
                     brl(w["revenue_per_day"])] for w in st["weekday"]]
    month_rows = [[m["label"] + (" (incompleto)" if m["incomplete"] else ""), str(m["days_with_records"]),
                   num(m["orders"]), brl(m["revenue"]), num(m["orders_per_day"], 1), brl(m["revenue_per_day"])]
                  for m in a["monthly"]]
    model_rows = [[c["label"] + (" (escolhido)" if c["model"] == rev["chosen_model"] else ""), pct(c["mape"]),
                   brl(c["mae"]), pct(c["rolling_mape"])] for c in rev["comparison"]]
    chosen_row = [i for i, c in enumerate(rev["comparison"]) if c["model"] == rev["chosen_model"]]
    model_list = "".join(f"<li><strong>{c['label']}:</strong> {c['description']}</li>" for c in rev["comparison"])
    forecast_rows = [[p["label"], brl(p["value"]), f"{brl(p['low80'])} a {brl(p['high80'])}",
                      f"{brl(p['low95'])} a {brl(p['high95'])}", num(o["value"], 1),
                      f"{num(o['low80'], 1)} a {num(o['high80'], 1)}"]
                     for p, o in zip(rev["forecast"], orders_fc["forecast"])]
    total_rows = [[p["label"], brl(p["month_total_if_assumed_days"]),
                   f"{brl(p['month_total_low80'])} a {brl(p['month_total_high80'])}"] for p in rev["forecast"]]
    check_rows = [[c["item"], c["calculado"], c["esperado"], "sim" if c["bate"] else "não"] for c in checks]
    band80 = rev["band80_half_width"]

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Relatório estatístico | Pizzaria do Vitto</title>
  <meta name="description" content="Relatório estatístico das vendas da Pizzaria do Vitto: cardápio, escala, sazonalidade, ticket médio e previsão.">
  <link rel="stylesheet" href="../assets/style.css">
  <link rel="stylesheet" href="../assets/report.css">
</head>
<body>
  {nav_html("report/index.html")}
  <main class="wrap report">
    <p class="eyebrow">Relatório estatístico</p>
    <h1>Vendas da Pizzaria do Vitto: o que os dados mostram para o cardápio e a escala do próximo ano</h1>
    <p class="muted">Período analisado: {s['start']} a {s['end']}. Fonte: arquivo de vendas fornecido pelo professor
    (<code>dados_do_vitto.csv</code>, {num(s['rows'])} linhas). A Pizzaria do Vitto é fictícia.</p>
    <p class="no-print"><a class="btn" href="{PDF_NAME}" download>Baixar o relatório em PDF</a></p>

    <section class="summary">
      <h2>Resumo: a conclusão primeiro</h2>
      <p class="big-idea">As vendas registradas foram estáveis: cerca de {num(s['orders_per_recorded_day'], 0)} pedidos e
      {brl(s['revenue_per_recorded_day'])} por dia com registro. O movimento varia mais de uma hora para outra do que
      de um dia da semana para outro. No cardápio, {len(leaders)} sabores lideram em quantidade e um grupo de
      {len(low)} sabores vende pouco em quantidade. A previsão para os próximos seis meses é de um nível parecido
      com o atual.</p>
      <ul>
        <li><strong>Cardápio:</strong> a mais vendida em quantidade é a Especial da Casa
        ({num(flavors['Especial da Casa']['quantity'])} pizzas). A de maior faturamento é a Frango Tailandesa
        ({brl(flavors['Frango Tailandesa']['revenue'])}). O tamanho G tem {pct(h['size_g_share_quantity'])} das
        pizzas e {pct(h['size_g_share_revenue'])} do faturamento.</li>
        <li><strong>Escala:</strong> 12h e 13h concentram {pct(h['lunch_peak_share'])} dos pedidos; 17h e 18h,
        {pct(h['dinner_peak_share'])}. Na média por dia com registro, os dias da semana vão de
        {num(wd[h['weekday_lowest']]['orders_per_day'], 1)} pedidos ({h['weekday_lowest'].lower()}) a
        {num(wd[h['weekday_highest']]['orders_per_day'], 1)} ({h['weekday_highest'].lower()}), uma diferença de
        {pct(h['weekday_spread_pct'])}.</li>
        <li><strong>Sazonalidade:</strong> o faturamento por dia com registro ficou entre
        {brl(h['monthly_revenue_per_day_min']['value'])} ({h['monthly_revenue_per_day_min']['month']}) e
        {brl(h['monthly_revenue_per_day_max']['value'])} ({h['monthly_revenue_per_day_max']['month']}). Os totais
        mensais acompanham o número de dias com registro. Agosto/2026 está incompleto e ficou de fora.</li>
        <li><strong>Ticket e pedidos:</strong> ticket médio de {brl(s['ticket_mean'])} e mediana de
        {brl(s['ticket_median'])}. {pct(h['up_to_two_pizzas_share'])} dos pedidos têm 1 ou 2 pizzas.</li>
        <li><strong>Previsão (ago/2026 a jan/2027):</strong> em torno de {brl(rev['forecast_mean'])} por dia com
        registro, com margem de mais ou menos {brl(band80)}. Essa é a faixa em que o valor real deve cair em 8 de
        cada 10 meses, se o padrão atual continuar. As diferenças entre os meses previstos são menores que essa
        margem.</li>
      </ul>
    </section>

    <div class="warning">
      <h2 class="h-inline">Antes de ler: quatro cuidados com estes dados</h2>
      <ol>
        <li><strong>Cada linha do arquivo é um item vendido (um sabor em um tamanho, que pode ter mais de uma
        pizza), não um pedido.</strong> Um pedido pode ter várias linhas. Por isso, pedidos são contados pelo código
        do pedido, e o ticket médio é o faturamento dividido pelo número de pedidos ({num(s['orders'])}), e não pelo
        número de linhas ({num(s['rows'])}).</li>
        <li><strong>Faltam muitos dias.</strong> Só {s['days_with_records']} dos {s['calendar_days']} dias entre
        {s['start']} e {s['end']} têm vendas registradas, de {h['days_per_complete_month_min']} a
        {h['days_per_complete_month_max']} em cada mês completo. O arquivo não diz se a pizzaria estava fechada ou se
        os registros não existem. Por isso, as comparações usam a <strong>média por dia com registro</strong>.</li>
        <li><strong>Agosto/2026 está incompleto:</strong> só tem os dias 01 e 03 ({brl(aug['revenue'])}). Esse mês
        não é comparado com os outros, não é tratado como queda e ficou fora da previsão.</li>
        <li><strong>Uma quantidade está vazia</strong> (linha {empty['id_venda']}, pedido {empty['id_pedido']}). Como
        o preço total dessa linha é igual ao preço unitário, ela foi contada como 1 pizza. Com esse ajuste, o total é
        {num(s['pizzas_fixed'])} pizzas. Ignorando a linha, são {num(s['pizzas_ignoring_empty'])}, o valor de
        referência do professor. A diferença é de 1 pizza e não muda nenhum ranking.</li>
      </ol>
    </div>

    <div class="kpis">{kpi_html}</div>

    <h2 class="newpage" id="cardapio">1. Cardápio: o que mais vende e o que vende pouco</h2>
    <p class="muted">"Mais vendida" depende da medida. Abaixo, sempre indicamos se é por <strong>quantidade</strong>
    (número de pizzas) ou por <strong>faturamento</strong> (valor em reais).</p>

    <h3>Em quantidade, {len(leaders)} sabores lideram quase empatados; em faturamento, a ordem muda</h3>
    {figure('flavors', 'Gráfico de barras com os 32 sabores, em pizzas vendidas e em faturamento')}
    <p class="reading"><strong>Leitura:</strong> em quantidade, {names(leaders)} vendem de
    {num(h['quantity_leaders_range'][0])} a {num(h['quantity_leaders_range'][1])} pizzas cada e somam
    {pct(h['quantity_leaders_share'])} das pizzas. O sabor seguinte, {h['quantity_next_after_leaders']['flavor']},
    vende {num(h['quantity_next_after_leaders']['quantity'])}. Em faturamento, os cinco primeiros são
    {names(h['top5_revenue'])}, com {pct(h['top5_revenue_share'])} do faturamento. Faturamento é quantidade vezes
    preço. Por isso, o Pepperoni é o {pep['rank_quantity']}º em quantidade, mas o {pep['rank_revenue']}º em
    faturamento: o preço médio dele é {brl(pep['avg_price'])} por pizza.</p>
    <p class="number"><strong>Número:</strong> Especial da Casa, {num(flavors['Especial da Casa']['quantity'])}
    pizzas (maior quantidade). Frango Tailandesa, {brl(flavors['Frango Tailandesa']['revenue'])} (maior
    faturamento).</p>

    <h3>Em quantidade e em faturamento, o último é o Brie Carre, que só existe no tamanho P; entre os demais, nove sabores vendem pouco</h3>
    <p class="reading"><strong>Leitura:</strong> o Brie Carre é o último em quantidade ({num(brie['quantity'])}
    pizzas) e em faturamento ({brl(brie['revenue'])}). Ele só é vendido no tamanho P e tem o maior preço médio do
    cardápio ({brl(brie['avg_price'])}), então a comparação com sabores vendidos em três tamanhos não é justa. Os
    dados não permitem saber o que pesa na venda dele. Entre os sabores vendidos em P, M e G, um grupo de
    {len(low)} vende de {num(h['low_sellers_range'][0])} a {num(h['low_sellers_range'][1])} pizzas cada (até
    {pct(h['low_sellers_share_each_max'])} do total cada um): {names(low)}. O sabor seguinte,
    {h['next_after_low_sellers']['flavor']}, vende {num(h['next_after_low_sellers']['quantity'])}. Em faturamento, os
    cinco últimos são {names(h['bottom5_revenue'])}.</p>
    <p class="number"><strong>Número:</strong> Brie Carre, {num(brie['quantity'])} pizzas
    ({pct(brie['share_quantity'])} do total). Grupo de baixa venda em quantidade: de
    {num(h['low_sellers_range'][0])} a {num(h['low_sellers_range'][1])} pizzas por sabor.</p>
    <p class="note-small">Sobre o nome: no arquivo, o nome simplificado deste sabor veio cortado
    ("{q['renamed_flavor']['original']}"). O nome completo é "{q['renamed_flavor']['full_name_in_csv']}". Neste
    relatório ele aparece como "Brie Carre". O arquivo original não foi alterado.</p>

    <h3>Em quantidade, a categoria Clássica lidera; em faturamento, as quatro categorias ficam próximas</h3>
    {figure('categories', 'Participação de cada categoria em pizzas, faturamento e preço médio')}
    <p class="reading"><strong>Leitura:</strong> a Clássica tem {pct(cats['Clássica']['share_quantity'])} das
    pizzas e o menor preço médio ({brl(cats['Clássica']['avg_price'])}). No faturamento, as quatro categorias ficam
    entre {pct(min(c['share_revenue'] for c in menu['categories']))} e
    {pct(max(c['share_revenue'] for c in menu['categories']))}. As categorias têm números diferentes de sabores:
    Clássica {cats['Clássica']['flavors']}, Especial {cats['Especial']['flavors']}, Frango
    {cats['Frango']['flavors']} e Vegetariana {cats['Vegetariana']['flavors']}.</p>
    <p class="number"><strong>Número:</strong> Clássica, {num(cats['Clássica']['quantity'])} pizzas e
    {brl(cats['Clássica']['revenue'])}.</p>

    <h3>O tamanho G lidera em quantidade e em faturamento, com quase metade do faturamento</h3>
    {figure('sizes', 'Participação de cada tamanho em pizzas, faturamento e preço médio')}
    <p class="reading"><strong>Leitura:</strong> o G é o tamanho mais vendido ({pct(sizes['G']['share_quantity'])}
    das pizzas) e o que mais fatura ({pct(sizes['G']['share_revenue'])}). O GG só existe para o sabor {gg_flavor}
    e tem {pct(sizes['GG']['share_quantity'])} das pizzas.</p>
    <p class="number"><strong>Número:</strong> G, {num(sizes['G']['quantity'])} pizzas e
    {brl(sizes['G']['revenue'])}.</p>

    <h2 class="newpage" id="escala">2. Escala: movimento por dia da semana e por hora</h2>

    <h3>Por dia com registro, o movimento é parecido em todos os dias da semana</h3>
    {figure('weekday', 'Total de pedidos e média por dia com registro, para cada dia da semana')}
    <p class="reading"><strong>Leitura:</strong> no total, a segunda tem mais pedidos
    ({num(wd['Segunda']['orders'])}) e o sábado tem menos ({num(wd['Sábado']['orders'])}). Mas o arquivo tem
    {wd['Segunda']['days_with_records']} segundas com registro contra {wd['Sábado']['days_with_records']} sábados,
    e o total depende de quantos dias entraram na conta. Na média por dia com registro, a quarta fica
    ligeiramente à frente ({num(wd['Quarta']['orders_per_day'], 1)} pedidos), seguida da segunda
    ({num(wd['Segunda']['orders_per_day'], 1)}), e o sábado é o menor ({num(wd['Sábado']['orders_per_day'], 1)}).
    A diferença entre o maior e o menor é de {num(h['weekday_spread_orders_per_day'], 1)} pedidos por dia
    ({pct(h['weekday_spread_pct'])}), pequena.</p>
    <p class="number"><strong>Número:</strong> de {num(wd['Sábado']['orders_per_day'], 1)} a
    {num(wd['Quarta']['orders_per_day'], 1)} pedidos por dia com registro.</p>
    {table(['Dia', 'Dias com registro', 'Pedidos (total)', 'Pedidos por dia', 'Faturamento por dia'], weekday_rows)}

    <h3>Dois picos por dia: almoço (12h e 13h) e fim de tarde (17h e 18h)</h3>
    {figure('hourly', 'Média de pedidos por dia com registro em cada hora')}
    <p class="reading"><strong>Leitura:</strong> o movimento começa às {h['hours_with_100_orders_or_more'][0]}h,
    sobe no almoço, cai às 14h e 15h, volta a subir no fim da tarde e cai depois das 18h (de
    {num(hourly[18]['orders_per_day'], 1)} pedidos às 18h para {num(hourly[19]['orders_per_day'], 1)} às 19h, na
    média por dia). As 12h são a hora mais movimentada. Os pedidos registrados às 9h, 10h e 23h são raros
    ({', '.join(f'{k}h: {v}' for k, v in h['rare_hours'].items())} no período inteiro).</p>
    <p class="number"><strong>Número:</strong> 12h e 13h somam {pct(h['lunch_peak_share'])} dos pedidos; 17h e 18h,
    {pct(h['dinner_peak_share'])}. Juntas, essas quatro horas têm {pct(h['four_peak_hours_share'])} dos
    pedidos.</p>

    <h3>O mesmo padrão de horário aparece em todos os dias da semana</h3>
    {figure('weekday_hour', 'Mapa de calor com a média de pedidos por dia da semana e hora')}
    <p class="reading"><strong>Leitura:</strong> em todos os sete dias da semana, as quatro horas mais movimentadas
    são 12h, 13h, 17h e 18h. Nos dados, a diferença entre horas é maior que a diferença entre dias da semana.</p>
    <p class="number"><strong>Número:</strong> nessas quatro horas, de {num(h['peak_hours_orders_per_hour_range'][0], 1)}
    a {num(h['peak_hours_orders_per_hour_range'][1], 1)} pedidos por hora, na média dos dias com registro.</p>

    <h2 class="newpage" id="sazonalidade">3. Sazonalidade: evolução mês a mês</h2>
    <h3>O faturamento por dia com registro variou pouco; os totais mensais acompanham os dias registrados</h3>
    {figure('monthly', 'Faturamento total do mês, faturamento por dia com registro e dias com registro')}
    <p class="reading"><strong>Leitura:</strong> o total do mês variou de {brl(h['monthly_total_min']['value'])}
    ({h['monthly_total_min']['month']}) a {brl(h['monthly_total_max']['value'])} ({h['monthly_total_max']['month']}),
    mas cada mês tem de {h['days_per_complete_month_min']} a {h['days_per_complete_month_max']} dias com registro.
    O total do mês e o número de dias andam juntos: a correlação é de {num(h['corr_month_total_vs_days'], 2)}, e 1
    seria andar exatamente juntos. Por dia com registro, a média dos {len(complete_months)} meses completos é
    {brl(h['monthly_revenue_per_day_mean'])}, com variação típica de {pct(h['monthly_revenue_per_day_cv_pct'])}
    para mais ou para menos. O mês mais fraco por dia foi {h['monthly_revenue_per_day_min']['month']}
    ({brl(h['monthly_revenue_per_day_min']['value'])}) e o mais forte, {h['monthly_revenue_per_day_max']['month']}
    ({brl(h['monthly_revenue_per_day_max']['value'])}). O arquivo não traz informações que expliquem essas
    variações. Como só há um ano e meio de dados, cada mês do ano aparece no máximo duas vezes, e não dá para
    afirmar que existe um padrão sazonal.</p>
    <p class="number"><strong>Número:</strong> {brl(h['monthly_revenue_per_day_mean'])} por dia com registro, na
    média dos {len(complete_months)} meses completos.</p>
    <div class="warning small"><strong>Agosto/2026 está incompleto:</strong> só tem os dias
    {' e '.join(f'{d:02d}' for d in aug['recorded_days'])}, com {num(aug['orders'])} pedidos e
    {brl(aug['revenue'])}. O valor baixo do mês não indica queda nas vendas, porque o mês só tem esses dois dias
    registrados.</div>
    {table(['Mês', 'Dias com registro', 'Pedidos', 'Faturamento', 'Pedidos por dia', 'Faturamento por dia'], month_rows, highlight_rows=[len(month_rows) - 1])}

    <h2 class="newpage" id="ticket">4. Ticket médio e composição dos pedidos</h2>
    <h3>Dois em cada três pedidos têm 1 ou 2 pizzas; o ticket médio fica acima da mediana</h3>
    {figure('composition', 'Distribuição de pizzas por pedido e do valor dos pedidos')}
    <p class="reading"><strong>Leitura:</strong> {pct(h['one_pizza_orders_share'])} dos pedidos têm uma pizza e
    {pct(h['up_to_two_pizzas_share'])} têm até duas. A mediana ({brl(s['ticket_median'])}) é o valor do meio:
    metade dos pedidos fica abaixo dela e metade acima. O ticket médio ({brl(s['ticket_mean'])}) é maior porque a
    média é sensível aos pedidos de valor alto, que vão até {brl(comp['ticket_max'])}. Por exemplo, os pedidos com 5
    pizzas ou mais são {pct(big['share'])} dos pedidos e somam {pct(comp['big_orders_share_revenue'])} do
    faturamento. O maior pedido teve {comp['max_pizzas_in_order']} pizzas. Em média, um pedido tem
    {num(s['pizzas_per_order_mean'], 2)} pizzas, e {num(comp['orders_with_more_than_one_size'])} pedidos
    ({pct(h['mixed_sizes_orders_share'])}) misturam tamanhos.</p>
    <p class="number"><strong>Número:</strong> ticket médio {brl(s['ticket_mean'])}; mediana {brl(s['ticket_median'])};
    metade dos pedidos entre {brl(comp['ticket_p25'])} e {brl(comp['ticket_p75'])}.</p>

    <h2 class="newpage" id="previsao">5. Previsão dos próximos meses</h2>
    <h3>A previsão indica um nível parecido com o atual, em torno de {brl(rev['forecast_mean'])} por dia com registro</h3>
    <p><strong>O que foi previsto.</strong> Como cada mês tem um número diferente de dias com registro, o total do
    mês não serve para comparar meses. A previsão é feita para o <strong>faturamento médio por dia com
    registro</strong> e para os <strong>pedidos médios por dia com registro</strong>. Os dias sem registro não foram
    preenchidos com zero. A série vai de {f['series_start']} a {f['series_end']} ({len(rev['history'])} meses);
    agosto/2026 ficou fora por estar incompleto.</p>
    <p><strong>O que é uma série temporal.</strong> É uma sequência de valores medidos ao longo do tempo, aqui um
    valor por mês. Um modelo de série temporal usa os meses passados para estimar os próximos.</p>
    <p><strong>Como o modelo foi escolhido.</strong> Foram testados {len(rev['comparison'])} modelos simples:</p>
    <ul class="small">{model_list}</ul>
    <p>Foram feitos dois testes. No primeiro, cada modelo aprendeu com os meses até mar/2026 e "previu"
    {', '.join(rev['test_months'])}, meses que ele não tinha visto. Depois, a previsão foi comparada com o que
    aconteceu. No segundo, o "teste mês a mês", cada mês de jan/2026 a jul/2026 foi previsto usando só os meses
    anteriores a ele. O erro é medido em porcentagem (erro percentual médio): 5% quer dizer que, em média, a
    previsão errou 5% para mais ou para menos.</p>
    {table(['Modelo', 'Erro no teste abr-jul/2026', 'Erro médio em R$ por dia', 'Erro no teste mês a mês'], model_rows, highlight_rows=chosen_row)}
    <p class="reading"><strong>Modelo escolhido: {chosen['label']}.</strong> O modelo "{lowest['label']}" teve o
    menor erro nos testes ({pct(lowest['mape'])}), mas usa um único ano de histórico: cada mês do ano foi observado
    uma só vez. A combinação fica com boa parte desse ganho ({pct(chosen['mape'])}, contra
    {pct(mean_model['mape'])} da média simples) e depende menos de um único ano. Por segurança, ela foi a escolhida.
    A suavização exponencial deu o mesmo resultado da média de todos os meses. Com só {len(rev['history']) - f['test_months']}
    meses de treino, isso é um indício, e não uma prova, de que a série não mudou de nível no período.</p>
    {figure('forecast_validation', 'Teste do modelo: valores reais e previstos de abril a julho de 2026', 'narrow')}
    <p class="muted small">Teste do modelo escolhido: o que ele previu para abr a jul/2026 (tracejado) e o que
    aconteceu (linha cheia).</p>
    {figure('forecast', 'Faturamento por dia com registro: real e previsão com faixa de incerteza')}
    <p class="reading"><strong>Leitura:</strong> para ago/2026 a jan/2027, a previsão fica em torno de
    {brl(rev['forecast_mean'])} por dia com registro, variando de {brl(rev['forecast_min'])} a
    {brl(rev['forecast_max'])} conforme o mês. Essas diferenças entre meses vêm da parte do modelo que repete o mesmo
    mês do ano anterior, observado uma única vez, e são menores que a margem de erro. Por isso, não devem ser lidas
    como um padrão sazonal. <strong>Margem de erro:</strong> com base nos erros do teste mês a mês, em 8 de cada 10
    meses o valor real deve cair dentro da faixa de mais ou menos {brl(band80)} em torno da previsão, e em 95 de cada
    100 meses, dentro da faixa mais larga, de mais ou menos {brl(rev['band95_half_width'])}. Para pedidos, a previsão
    fica em torno de {num(orders_fc['forecast_mean'], 1)} por dia com registro, com margem de mais ou menos
    {num(orders_fc['band80_half_width'], 1)} pedidos (faixa de 80%).</p>
    {table(['Mês', 'Faturamento por dia (previsão)', 'Faixa de 80%', 'Faixa de 95%', 'Pedidos por dia (previsão)', 'Faixa de 80% (pedidos)'], forecast_rows)}
    <p><strong>E o total do mês?</strong> Ele depende de quantos dias o mês vai ter com registro, e isso o arquivo
    não permite prever. Como referência, se o mês tiver {f['assumed_days_per_month']} dias com registro, que é a
    mediana dos meses completos (mínimo de {h['days_per_complete_month_min']} e máximo de
    {h['days_per_complete_month_max']} dias), o total seria:</p>
    {table(['Mês', 'Total se houver ' + str(f['assumed_days_per_month']) + ' dias com registro', 'Faixa de 80%'], total_rows)}
    <p class="number"><strong>Número:</strong> previsão média de {brl(rev['forecast_mean'])} por dia com registro,
    com margem de mais ou menos {brl(band80)} (faixa de 80%); erro do modelo escolhido no teste de abr a jul/2026:
    {pct(chosen['mape'])}.</p>

    <h2 class="newpage" id="decisao">6. Pontos para a decisão do Vitto</h2>
    <p>Os dados mostram padrões de venda, mas não mostram as causas. Cada ponto abaixo vem junto com o limite do
    que os dados permitem afirmar.</p>
    <ul class="decisions">
      <li><strong>Manter os líderes do cardápio.</strong> Os {len(leaders)} líderes em quantidade somam
      {pct(h['quantity_leaders_share'])} das pizzas, e os cinco maiores em faturamento somam
      {pct(h['top5_revenue_share'])} do faturamento. <em>Limite:</em> o arquivo não tem custos, então não é possível
      saber quais sabores dão mais lucro.</li>
      <li><strong>Revisar com cuidado os sabores de menor venda em quantidade.</strong> O grupo de {len(low)} sabores
      com {num(h['low_sellers_range'][0])} a {num(h['low_sellers_range'][1])} pizzas cada e o Brie Carre, que só existe
      em P. <em>Limite:</em> vender pouco não quer dizer dar prejuízo, e o arquivo não tem custos nem mostra se um
      sabor influencia a compra de outros.</li>
      <li><strong>Reforçar a equipe nos horários de pico</strong> (12h e 13h, 17h e 18h), que se repetem em todos os
      dias da semana. <em>Limite:</em> o arquivo não informa a escala atual nem quantos pedidos a equipe consegue
      atender por hora, então não dá para saber se já há gente suficiente. A hora registrada é a do pedido, não a do
      preparo, da entrega ou do atendimento no salão.</li>
      <li><strong>Escala parecida entre os dias da semana.</strong> Na média por dia com registro, a diferença entre
      os dias é pequena ({pct(h['weekday_spread_pct'])}). <em>Limite:</em> como faltam muitos dias no arquivo e não
      se sabe se a pizzaria estava fechada neles, não dá para concluir em quais dias ela abre.</li>
      <li><strong>Planejar com base na média por dia com registro</strong>, em torno de {brl(rev['forecast_mean'])},
      usando a faixa de incerteza. <em>Limite:</em> a previsão supõe que o padrão dos últimos meses continua.
      Mudanças de preço, cardápio ou concorrência não estão no modelo.</li>
    </ul>

    <h2 id="suposicoes">Suposições feitas</h2>
    <ol>
      <li>A linha com quantidade vazia (linha {empty['id_venda']}) vale 1 pizza, porque o preço total é igual ao
      unitário. O total de referência do professor ({num(s['pizzas_ignoring_empty'])}) também é informado.</li>
      <li>Dias sem nenhuma venda no arquivo foram tratados como "sem informação", e não como dias de venda zero. As
      médias por dia usam só os dias com registro.</li>
      <li>Agosto/2026 foi tratado como mês incompleto e ficou fora das comparações e da previsão.</li>
      <li>O sabor "{q['renamed_flavor']['original']}" foi chamado de "Brie Carre", a partir do nome completo do
      arquivo.</li>
      <li>A Grega GG aparece com dois preços ({' e '.join(f"{brl(p['price'])} em {num(p['lines'])} linhas" for p in grega_prices)}),
      sem um padrão de mudança no tempo. Os valores foram usados como estão no arquivo.</li>
      <li>Os preços do arquivo são os valores efetivamente cobrados. O arquivo não traz descontos, taxas de entrega
      nem cancelamentos.</li>
      <li>Os grupos de "líderes" e de "baixa venda" foram definidos pelo maior salto de quantidade entre um sabor e
      o seguinte, para não separar sabores quase empatados.</li>
      <li>A previsão supõe que o comportamento dos meses analisados continua. A margem de erro foi calculada com
      apenas {rev['rolling_errors_count']} erros do teste mês a mês, supõe que os erros se distribuem de forma
      simétrica (distribuição normal) e usa a mesma largura para os 6 meses. Para os meses mais distantes, a
      incerteza real deve ser maior. O total mensal da previsão supõe {f['assumed_days_per_month']} dias com
      registro, apenas como referência.</li>
    </ol>

    <h2 id="limitacoes">Limitações: o que os dados não permitem concluir</h2>
    <ul>
      <li><strong>Por que faltam dias.</strong> Não é possível saber se nos {s['calendar_days'] - s['days_with_records']}
      dias sem registro a pizzaria estava fechada ou se os registros se perderam. Por isso, não se pode calcular o
      faturamento real do ano nem dizer em que dias ela abre.</li>
      <li><strong>Causas.</strong> O arquivo não tem clima, promoções, feriados, preços de concorrentes, canal de
      venda (salão ou entrega) nem dados de clientes. Os padrões mostrados, como os picos de horário ou o mês mais
      fraco, não têm explicação nos dados, e correlação não é causa.</li>
      <li><strong>Lucro.</strong> Sem custos de ingredientes e de pessoal, faturamento não indica lucro. Um sabor que
      vende pouco pode ser lucrativo, e um que vende muito pode ter margem baixa.</li>
      <li><strong>Sazonalidade anual.</strong> Com um ano e meio de dados, cada mês do ano aparece no máximo duas
      vezes. Não dá para afirmar que existe um padrão que se repete todo ano.</li>
      <li><strong>Previsão.</strong> A previsão é uma estimativa com margem de erro, e não uma garantia. A margem
      vem de poucos testes ({rev['rolling_errors_count']} meses) e a previsão não diz quantos dias cada mês terá com
      registro.</li>
      <li><strong>Equipe.</strong> O arquivo não informa a escala atual nem a capacidade de atendimento. Ele mostra
      quando há mais pedidos, mas não quantas pessoas são necessárias.</li>
      <li><strong>Comparações entre sabores.</strong> Sabores vendidos em menos tamanhos (Brie Carre, Mega Carne,
      Cinco Queijos, Quatro Queijos) não podem ser comparados de forma justa com os vendidos em três tamanhos.</li>
      <li><strong>Hora.</strong> A hora é a do registro do pedido, que pode ser diferente da hora de preparo ou de
      entrega.</li>
    </ul>

    <h2>Recapitulando</h2>
    <p>As vendas foram estáveis: no período todo, a média foi de {num(s['orders_per_recorded_day'], 0)} pedidos e
    {brl(s['revenue_per_recorded_day'])} por dia com registro. No cardápio, a Especial da Casa lidera em quantidade e
    a Frango Tailandesa em faturamento, e o tamanho G tem quase metade do faturamento. Para a escala, os picos são
    12h e 13h e 17h e 18h, em todos os dias da semana, e os dias da semana se parecem quando se usa a média por
    dia. Para os próximos meses, a previsão é de um nível parecido, em torno de {brl(rev['forecast_mean'])} por dia,
    com margem de mais ou menos {brl(band80)}. Tudo isso vale para os dias com registro no arquivo.</p>

    <h2 id="uso-de-ia">Nota sobre o uso de IA e a conferência dos números</h2>
    <div class="note">
      <p><strong>Ferramenta usada:</strong> Claude Code (Anthropic), modelo Claude Opus 5.5.</p>
      <p><strong>O que a IA fez:</strong> escreveu os programas em Python que leem o arquivo, conferem os números,
      calculam os resultados, desenham os gráficos e montam este relatório. Nenhum número foi digitado de memória:
      todos vêm dos arquivos de resultado em <code>outputs/</code>, gerados pelos programas da pasta
      <code>scripts/</code>. Depois de pronto, um segundo agente de IA, no papel de "gerente cético", revisou o
      relatório em busca de afirmações sem evidência, conclusões de causa e itens faltando. Os pontos válidos
      foram corrigidos.</p>
      <p><strong>O que o aluno confere antes da publicação:</strong> os números de controle do professor contra a
      conferência automática (tabela abaixo), a leitura de cada gráfico, as suposições e as limitações.</p>
      <p><strong>Conferência automática:</strong> {checks_ok} de {len(checks)} itens batem com os valores de
      referência.</p>
    </div>

    <h2 class="newpage" id="apendice">Apêndice A: os 32 sabores</h2>
    {table(['Sabor', 'Categoria', 'Tamanhos', 'Pizzas', 'Posição (pizzas)', 'Faturamento', 'Posição (faturamento)', 'Preço médio'], flavor_rows, numeric_from=3)}

    <h2>Apêndice B: conferência dos números de controle</h2>
    {table(['Item', 'Calculado', 'Esperado', 'Bate'], check_rows)}

    <p class="muted small">Princípios de visualização seguidos: ver <code>docs/design_principles.md</code>, baseado no
    livro "Storytelling com Dados", de Cole Nussbaumer Knaflic.</p>
  </main>
  <footer class="site-footer">
    <div class="wrap">Trabalho acadêmico sobre uso de IA. Dados fictícios fornecidos pelo professor.</div>
  </footer>
</body>
</html>
"""


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    edge = next((p for p in EDGE_PATHS if p.exists()), None)
    if edge is None:
        raise SystemExit("Microsoft Edge não encontrado; o PDF não foi gerado.")
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--run-all-compositor-stages-before-draw", "--virtual-time-budget=10000",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, capture_output=True)


def main() -> None:
    a = json.loads((OUTPUTS / "analysis.json").read_text(encoding="utf-8"))
    f = json.loads((OUTPUTS / "forecast.json").read_text(encoding="utf-8"))
    checks = json.loads((OUTPUTS / "control_check.json").read_text(encoding="utf-8"))
    html_path = REPORT_DIR / "index.html"
    html_path.write_text(build_html(a, f, checks), encoding="utf-8")
    print_pdf(html_path, REPORT_DIR / PDF_NAME)
    print(f"Relatório salvo em {html_path} e {REPORT_DIR / PDF_NAME}")


if __name__ == "__main__":
    main()
