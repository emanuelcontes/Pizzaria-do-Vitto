"""Etapa 3 e 5: previsão por série temporal.

Série prevista: média mensal POR DIA COM REGISTRO (faturamento e pedidos), de jan/2025 a jul/2026.
Agosto/2026 (só 2 dias) fica fora do treino. Não se preenchem dias ausentes com zero: como o arquivo não diz
se a pizzaria fechou ou se faltam registros, o valor do mês é dividido pelos dias que têm registro.

Validação, em duas formas:
1) separação dos últimos meses: treino até mar/2026, teste em abr a jul/2026 (4 meses que o modelo não viu);
2) previsões mês a mês de jan/2026 a jul/2026, cada uma usando só os meses anteriores.
O erro é medido pelo erro percentual médio (MAPE).

Escolha (ver CHOSEN_MODEL): "Mesmo mês do ano anterior" teve o menor erro nos dois testes, mas usa um único ano
de histórico (cada mês do ano foi observado uma só vez). A combinação meio a meio com a média de todos os meses
fica com a maior parte do ganho e depende menos de um único ano; por segurança, ela é o modelo usado.
A faixa de incerteza vem dos erros das previsões mês a mês (validação 2).

Saída: outputs/forecast.json
Uso: python scripts/forecast_sales.py
"""
import json
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import SimpleExpSmoothing

from vitto_data import MONTHS_PT, OUTPUTS

TEST_MONTHS = 4
HORIZON = 6
ROLLING_FIRST_ORIGIN = 12  # previsões mês a mês a partir do 13º mês (jan/2026), para o modelo sazonal funcionar
CHOSEN_MODEL = "combined"
Z80, Z95 = 1.2816, 1.96


def ses_forecast(train: np.ndarray, steps: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = SimpleExpSmoothing(train, initialization_method="estimated").fit()
    return np.asarray(fit.forecast(steps))


def linear_trend(train: np.ndarray, steps: int) -> np.ndarray:
    x = np.arange(len(train))
    slope, intercept = np.polyfit(x, train, 1)
    return intercept + slope * np.arange(len(train), len(train) + steps)


def seasonal_naive(train: np.ndarray, steps: int) -> np.ndarray:
    # mesmo mês do ano anterior; só funciona se houver 12 meses antes de cada mês previsto
    return np.array([train[len(train) + h - 12] for h in range(steps)])


MODELS = {
    "historical_mean": ("Média de todos os meses", "Repete a média de todos os meses anteriores.",
                        lambda t, n: np.repeat(t.mean(), n)),
    "naive": ("Último mês", "Repete o valor do último mês conhecido.", lambda t, n: np.repeat(t[-1], n)),
    "moving_average_3": ("Média dos últimos 3 meses", "Repete a média dos 3 meses mais recentes.",
                         lambda t, n: np.repeat(t[-3:].mean(), n)),
    "simple_exp_smoothing": ("Suavização exponencial simples",
                             "Média ponderada em que os meses recentes pesam mais; o peso é escolhido pelos dados.",
                             ses_forecast),
    "linear_trend": ("Tendência linear", "Traça uma reta pelos meses e a prolonga.", linear_trend),
    "seasonal_naive": ("Mesmo mês do ano anterior", "Repete o valor do mesmo mês um ano antes.", seasonal_naive),
    "combined": ("Combinação: média + mesmo mês do ano anterior",
                 "Metade da média de todos os meses e metade do valor do mesmo mês um ano antes.",
                 lambda t, n: 0.5 * np.repeat(t.mean(), n) + 0.5 * seasonal_naive(t, n)),
}


def errors(actual: np.ndarray, predicted: np.ndarray) -> dict:
    diff = predicted - actual
    return {"mae": round(float(np.abs(diff).mean()), 4),
            "mape": round(float(100 * np.abs(diff / actual).mean()), 4),
            "rmse": round(float(np.sqrt((diff ** 2).mean())), 4)}


def rolling_one_step_errors(series: np.ndarray, model, first_origin: int) -> np.ndarray:
    out = []
    for end in range(first_origin, len(series)):
        out.append(model(series[:end], 1)[0] - series[end])
    return np.array(out)


def month_label(period: pd.Period) -> str:
    return f"{MONTHS_PT[period.month - 1]}/{period.year}"


def forecast_metric(months: list, values: np.ndarray, name: str) -> dict:
    train, test = values[:-TEST_MONTHS], values[-TEST_MONTHS:]
    rolling_actual = values[ROLLING_FIRST_ORIGIN:]
    comparison = []
    for key, (label, description, model) in MODELS.items():
        pred = model(train, TEST_MONTHS)
        rolling_err = rolling_one_step_errors(values, model, ROLLING_FIRST_ORIGIN)
        comparison.append({"model": key, "label": label, "description": description,
                           "test_predictions": [round(float(p), 4) for p in pred], **errors(test, pred),
                           "rolling_mape": round(float(100 * np.abs(rolling_err / rolling_actual).mean()), 4),
                           "rolling_rmse": round(float(np.sqrt((rolling_err ** 2).mean())), 4)})
    comparison.sort(key=lambda m: m["mape"])
    model = MODELS[CHOSEN_MODEL][2]

    # Faixa de incerteza: erros das previsões mês a mês do modelo escolhido.
    rolling = rolling_one_step_errors(values, model, ROLLING_FIRST_ORIGIN)
    spread = float(np.sqrt((rolling ** 2).mean()))
    future = model(values, HORIZON)
    last = pd.Period(months[-1], "M")
    future_months = [last + h for h in range(1, HORIZON + 1)]
    return {
        "metric": name,
        "chosen_model": CHOSEN_MODEL,
        "chosen_label": MODELS[CHOSEN_MODEL][0],
        "chosen_description": MODELS[CHOSEN_MODEL][1],
        "lowest_test_error": comparison[0]["label"],
        "test_months": [month_label(pd.Period(m, "M")) for m in months[-TEST_MONTHS:]],
        "test_actual": [round(float(v), 4) for v in test],
        "comparison": comparison,
        "uncertainty": {"method": "raiz do erro quadrático médio de previsões de 1 mês feitas de jan/2026 a jul/2026",
                        "rolling_errors": [round(float(e), 4) for e in rolling], "rmse": round(spread, 4)},
        "history": [{"month": m, "label": month_label(pd.Period(m, "M")), "value": round(float(v), 4)}
                    for m, v in zip(months, values)],
        "forecast": [{"month": str(p), "label": month_label(p), "value": round(float(v), 4),
                      "low80": round(float(v - Z80 * spread), 4), "high80": round(float(v + Z80 * spread), 4),
                      "low95": round(float(v - Z95 * spread), 4), "high95": round(float(v + Z95 * spread), 4)}
                     for p, v in zip(future_months, future)],
    }


def main() -> None:
    analysis = json.loads((OUTPUTS / "analysis.json").read_text(encoding="utf-8"))
    complete = [m for m in analysis["monthly"] if not m["incomplete"]]
    months = [m["month"] for m in complete]
    days = np.array([m["days_with_records"] for m in complete])
    assumed_days = int(np.median(days))

    result = {
        "series_start": complete[0]["label"],
        "series_end": complete[-1]["label"],
        "excluded": "ago/2026 (só os dias 01 e 03)",
        "test_months": TEST_MONTHS,
        "horizon": HORIZON,
        "approach": "média por dia com registro",
        "assumed_days_per_month": assumed_days,
        "assumed_days_note": f"mediana dos dias com registro nos {len(complete)} meses completos "
                             f"(mínimo {days.min()}, máximo {days.max()})",
        "revenue_per_day": forecast_metric(months, np.array([m["revenue_per_day"] for m in complete]),
                                           "faturamento por dia com registro (R$)"),
        "orders_per_day": forecast_metric(months, np.array([m["orders_per_day"] for m in complete]),
                                          "pedidos por dia com registro"),
    }
    for f in result["revenue_per_day"]["forecast"]:
        f["month_total_if_assumed_days"] = round(f["value"] * assumed_days, 4)
        f["month_total_low80"] = round(f["low80"] * assumed_days, 4)
        f["month_total_high80"] = round(f["high80"] * assumed_days, 4)

    for key in ("revenue_per_day", "orders_per_day"):
        values = [p["value"] for p in result[key]["forecast"]]
        first = result[key]["forecast"][0]
        result[key]["forecast_mean"] = round(float(np.mean(values)), 4)
        result[key]["forecast_min"] = round(float(min(values)), 4)
        result[key]["forecast_max"] = round(float(max(values)), 4)
        result[key]["band80_half_width"] = round(first["high80"] - first["value"], 4)
        result[key]["band95_half_width"] = round(first["high95"] - first["value"], 4)
        result[key]["rolling_errors_count"] = len(result[key]["uncertainty"]["rolling_errors"])

    (OUTPUTS / "forecast.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for key in ("revenue_per_day", "orders_per_day"):
        r = result[key]
        print(f"\n{r['metric']}: escolhido = {r['chosen_label']} (faixa: +/- {r['uncertainty']['rmse']})")
        for c in r["comparison"]:
            print(f"  {c['label']:<46} teste MAPE {c['mape']:>5}%  mês a mês MAPE {c['rolling_mape']:>5}%")
        print("  previsão:", [(f["label"], f["value"]) for f in r["forecast"]])


if __name__ == "__main__":
    main()
