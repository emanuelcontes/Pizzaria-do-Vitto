"""Etapa 4: monta os slides (slides/index.html) e o PDF para baixar a partir de outputs/.

Versão resumida do relatório: um recado por slide, título que diz a conclusão, pouco texto e os mesmos
gráficos (report/charts/) e números (outputs/) do relatório.

Uso: python scripts/build_slides.py   (rodar depois de make_charts.py)
"""
import json

from build_report import nav_html, print_pdf
from vitto_data import OUTPUTS, ROOT, brl, num

SLIDES_DIR = ROOT / "slides"
PDF_NAME = "slides_pizzaria_vitto.pdf"


def pct(value, decimals=1):
    return f"{num(value, decimals)}%"


def slide(title, body, kicker="", note=""):
    kicker_html = f'<p class="kicker">{kicker}</p>' if kicker else ""
    note_html = f'<p class="slide-note">{note}</p>' if note else ""
    return f"""
    <section class="slide">
      <div class="slide-inner">
        {kicker_html}
        <h2>{title}</h2>
        <div class="slide-body">{body}</div>
        {note_html}
      </div>
    </section>"""


def chart(name, alt):
    return f'<img class="chart" src="../report/charts/{name}.svg" alt="{alt}">'


def big_numbers(items):
    cells = "".join(f'<div class="big"><span class="big-value">{v}</span><span class="big-label">{k}</span></div>'
                    for k, v in items)
    return f'<div class="bigs">{cells}</div>'


def build_html(a, f):
    s, h, menu, st, comp = a["summary"], a["highlights"], a["menu"], a["staffing"], a["composition"]
    flavors = {x["flavor"]: x for x in menu["flavors"]}
    sizes = {z["name"]: z for z in menu["sizes"]}
    wd = {w["weekday"]: w for w in st["weekday"]}
    rev = f["revenue_per_day"]
    chosen = next(c for c in rev["comparison"] if c["model"] == rev["chosen_model"])
    band80 = rev["band80_half_width"]
    aug = next(m for m in a["monthly"] if m["incomplete"])
    leaders, low = h["quantity_leaders"], h["low_sellers_three_sizes"]

    slides = [
        slide("Vendas da Pizzaria do Vitto: o que os dados mostram para o cardápio e a escala",
              f'<p class="lead-slide">Análise das vendas registradas de {s["start"]} a {s["end"]}</p>'
              '<p class="muted-slide">Versão resumida do relatório estatístico. Dados fictícios fornecidos pelo '
              'professor.</p>', kicker="Apresentação"),
        slide(f"Em resumo: vendas estáveis, picos na hora do dia e {len(leaders)} sabores na liderança em quantidade",
              f"""<ul>
                <li>Cerca de <strong>{num(s['orders_per_recorded_day'], 0)} pedidos</strong> e
                <strong>{brl(s['revenue_per_recorded_day'])}</strong> por dia com registro.</li>
                <li>Picos às <strong>12h e 13h</strong> e às <strong>17h e 18h</strong>, em todos os dias da
                semana.</li>
                <li>Especial da Casa lidera em quantidade e Frango Tailandesa em faturamento.</li>
                <li>Previsão para ago/2026 a jan/2027: em torno de <strong>{brl(rev['forecast_mean'])}</strong>
                por dia com registro, nível parecido com o atual.</li>
              </ul>""", kicker="A conclusão primeiro"),
        slide(f"Só {s['days_with_records']} dos {s['calendar_days']} dias do período têm vendas registradas",
              big_numbers([("dias com registro", f"{s['days_with_records']} de {s['calendar_days']}"),
                           ("dias registrados em ago/2026", f"{len(aug['recorded_days'])}"),
                           ("linhas (itens), não pedidos", num(s["rows"]))]) +
              """<p>Por isso, as comparações usam a <strong>média por dia com registro</strong>. Agosto/2026 fica
              fora das comparações e da previsão.</p>""",
              kicker="Cuidados com os dados",
              note=f"Uma linha sem quantidade foi contada como 1 pizza: {num(s['pizzas_fixed'])} pizzas com o "
                   f"ajuste e {num(s['pizzas_ignoring_empty'])} sem a linha (valor de referência do professor)."),
        slide("Os números do período",
              big_numbers([("faturamento", brl(s["revenue"])), ("pedidos", num(s["orders"])),
                           ("ticket médio por pedido", brl(s["ticket_mean"])),
                           ("pizzas vendidas", num(s["pizzas_fixed"]))]),
              kicker="Visão geral", note=f"Ticket mediano: {brl(s['ticket_median'])}. Período: {s['start']} a {s['end']}."),
        slide(f"Em quantidade, {len(leaders)} sabores lideram quase empatados; em faturamento, a ordem muda",
              chart("flavors_top10", "Os 10 sabores mais vendidos, em pizzas e faturamento"),
              kicker="Cardápio",
              note=f"Mais vendida em quantidade: Especial da Casa ({num(flavors['Especial da Casa']['quantity'])}). "
                   f"Maior faturamento: Frango Tailandesa ({brl(flavors['Frango Tailandesa']['revenue'])})."),
        slide("Em quantidade e faturamento, o último é o Brie Carre, que só existe no tamanho P",
              big_numbers([("pizzas de Brie Carre (só P)", num(flavors["Brie Carre"]["quantity"])),
                           (f"pizzas por sabor nos {len(low)} de menor venda",
                            f"{num(h['low_sellers_range'][0])} a {num(h['low_sellers_range'][1])}")]) +
              f"<p>Entre os sabores vendidos em P, M e G, {len(low)} vendem pouco em quantidade: "
              f"{', '.join(low[:-1])} e {low[-1]}.</p>",
              kicker="Cardápio",
              note=f"O seguinte, {h['next_after_low_sellers']['flavor']}, vende "
                   f"{num(h['next_after_low_sellers']['quantity'])}. Vender pouco não quer dizer dar prejuízo: o "
                   f"arquivo não tem custos."),
        slide(f"O tamanho G tem {pct(h['size_g_share_quantity'], 0)} das pizzas e "
              f"{pct(h['size_g_share_revenue'], 0)} do faturamento",
              chart("sizes", "Participação de cada tamanho"), kicker="Cardápio",
              note=f"O GG só existe para a {h['gg_only_flavor'][0]}."),
        slide("Na média por dia com registro, os dias da semana se parecem",
              chart("weekday", "Pedidos por dia da semana: total e média por dia com registro"), kicker="Escala",
              note=f"O total engana: há {wd['Segunda']['days_with_records']} segundas registradas e "
                   f"{wd['Sábado']['days_with_records']} sábados. Na média, a diferença é de "
                   f"{pct(h['weekday_spread_pct'])}."),
        slide("Dois picos por dia: 12h e 13h, 17h e 18h",
              chart("hourly", "Pedidos por hora do dia"), kicker="Escala",
              note=f"Essas quatro horas concentram {pct(h['four_peak_hours_share'])} dos pedidos."),
        slide("O padrão de horário se repete em todos os dias da semana",
              chart("weekday_hour", "Mapa de calor: pedidos por dia da semana e hora"), kicker="Escala",
              note="Nos dados, a diferença entre horas é maior que a diferença entre dias da semana."),
        slide("Por dia com registro, o faturamento variou pouco de um mês para outro",
              chart("monthly", "Faturamento mensal, por dia com registro e dias com registro"),
              kicker="Sazonalidade",
              note=f"Média de {brl(h['monthly_revenue_per_day_mean'])} por dia com registro. Agosto/2026 está "
                   f"incompleto (só os dias 01 e 03)."),
        slide(f"{pct(h['up_to_two_pizzas_share'], 0)} dos pedidos têm 1 ou 2 pizzas",
              chart("composition", "Pizzas por pedido e valor dos pedidos"), kicker="Ticket e pedidos",
              note=f"Ticket médio {brl(s['ticket_mean'])}, acima da mediana de {brl(s['ticket_median'])}: a média "
                   f"sente os pedidos de valor alto. Pedidos com 5 pizzas ou mais são "
                   f"{pct(comp['big_orders_share_orders'])} dos pedidos e {pct(comp['big_orders_share_revenue'])} "
                   f"do faturamento."),
        slide(f"Previsão: nível parecido com o atual, em torno de {brl(rev['forecast_mean'])} por dia com registro",
              chart("forecast", "Previsão do faturamento por dia com registro"), kicker="Previsão",
              note=f"Margem de mais ou menos {brl(band80)} por dia (o valor deve cair nessa faixa em 8 de cada 10 "
                   f"meses); as diferenças entre os meses previstos são menores que ela. Modelo: "
                   f"{chosen['label'].lower()}; erro no teste de abr a jul/2026: {pct(chosen['mape'])}."),
        slide("O que considerar na decisão, e o limite de cada ponto",
              """<ul>
                <li><strong>Manter os líderes do cardápio.</strong> <span class="limit">Sem custos no arquivo, não
                se sabe qual sabor dá mais lucro.</span></li>
                <li><strong>Revisar com cuidado os sabores de menor venda em quantidade.</strong> <span class="limit">
                Vender pouco não é o mesmo que dar prejuízo.</span></li>
                <li><strong>Reforçar a equipe às 12h e 13h e às 17h e 18h.</strong> <span class="limit">O arquivo não
                informa a escala atual nem a capacidade de atendimento.</span></li>
                <li><strong>Planejar com a média por dia e a faixa da previsão.</strong> <span class="limit">A
                previsão supõe que o padrão atual continua.</span></li>
              </ul>""", kicker="Para decidir"),
        slide("O que os dados não permitem concluir",
              f"""<ul>
                <li>Se nos {s['calendar_days'] - s['days_with_records']} dias sem registro a pizzaria estava
                fechada.</li>
                <li>Por que as vendas variam: não há clima, promoções, feriados nem dados de clientes.</li>
                <li>Lucro: não há custos.</li>
                <li>Um padrão que se repete todo ano: há só um ano e meio de dados.</li>
              </ul>""", kicker="Limitações",
              note="Suposições e limitações completas estão no relatório."),
        slide("Como este trabalho foi feito",
              """<p>Feito com o <strong>Claude Code</strong> (Anthropic), modelo Claude Opus 5.5. A IA escreveu os
              programas que leem os dados, calculam os resultados e desenham os gráficos; todo número vem desses
              programas, não da memória do modelo. Um segundo agente de IA, no papel de "gerente cético", revisou
              o relatório. Antes da publicação, o aluno confere os números de controle, os gráficos, as suposições e
              as limitações.</p>
              <p>Relatório completo, dashboard e guia do projeto: no site do trabalho.</p>""",
              kicker="Nota sobre o uso de IA"),
    ]

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Slides | Pizzaria do Vitto</title>
  <meta name="description" content="Versão em slides do relatório estatístico da Pizzaria do Vitto.">
  <link rel="stylesheet" href="../assets/style.css">
  <link rel="stylesheet" href="../assets/slides.css">
</head>
<body>
  {nav_html("slides/index.html")}
  <main class="wrap">
    <div class="no-print deck-intro">
      <h1>Slides</h1>
      <p class="muted">Versão resumida do <a href="../report/index.html">relatório</a>, com {len(slides)} slides e os
      mesmos números. Para apresentar, use o botão abaixo e as setas do teclado; Esc sai da tela cheia.</p>
      <p><button class="btn" id="present" type="button">Apresentar em tela cheia</button>
      <a class="btn secondary" href="{PDF_NAME}" download>Baixar os slides em PDF</a></p>
    </div>
    <div class="deck" id="deck">{"".join(slides)}
    </div>
  </main>
  <footer class="site-footer no-print">
    <div class="wrap">Trabalho acadêmico sobre uso de IA. Dados fictícios fornecidos pelo professor.</div>
  </footer>
  <script>
  (function () {{
    var deck = document.getElementById("deck");
    var slides = deck.querySelectorAll(".slide");
    var current = 0;
    function show(i) {{
      current = Math.max(0, Math.min(slides.length - 1, i));
      slides.forEach(function (s, k) {{ s.classList.toggle("active", k === current); }});
    }}
    document.getElementById("present").addEventListener("click", function () {{
      deck.classList.add("presenting");
      show(0);
      if (deck.requestFullscreen) deck.requestFullscreen();
    }});
    document.addEventListener("fullscreenchange", function () {{
      if (!document.fullscreenElement) deck.classList.remove("presenting");
    }});
    document.addEventListener("keydown", function (e) {{
      if (!deck.classList.contains("presenting")) return;
      if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") {{ e.preventDefault(); show(current + 1); }}
      if (e.key === "ArrowLeft" || e.key === "PageUp") {{ e.preventDefault(); show(current - 1); }}
    }});
    deck.addEventListener("click", function (e) {{
      if (deck.classList.contains("presenting")) show(current + (e.clientX > window.innerWidth / 3 ? 1 : -1));
    }});
  }})();
  </script>
</body>
</html>
"""


def main() -> None:
    a = json.loads((OUTPUTS / "analysis.json").read_text(encoding="utf-8"))
    f = json.loads((OUTPUTS / "forecast.json").read_text(encoding="utf-8"))
    html_path = SLIDES_DIR / "index.html"
    html_path.write_text(build_html(a, f), encoding="utf-8")
    print_pdf(html_path, SLIDES_DIR / PDF_NAME)
    print(f"Slides salvos em {html_path} e {SLIDES_DIR / PDF_NAME}")


if __name__ == "__main__":
    main()
