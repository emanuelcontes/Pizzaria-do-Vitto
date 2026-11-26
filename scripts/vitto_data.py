"""Leitura única do CSV do professor, usada por todos os scripts.

Regras aplicadas aqui (ver CLAUDE.md, seção Dados e Armadilhas):
- separador ';' e decimal com vírgula: tudo é lido como texto e convertido;
- quantidade vazia (armadilha 3): a coluna original 'quantidade' fica como está
  (vazia = NaN) e a coluna nova 'quantity_fixed' recebe 1 quando o preço total é
  igual ao unitário, o que mostra que foi vendida uma pizza.
"""
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "dados_do_vitto.csv"
OUTPUTS = ROOT / "outputs"

WEEKDAYS = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]  # 1..7
SIZES = ["P", "M", "G", "GG"]
MONTHS_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def to_number(text: pd.Series) -> pd.Series:
    """Converte '1.234,56' ou '66,25' em número. Texto vazio vira NaN."""
    cleaned = text.str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(cleaned.replace("", None), errors="coerce")


def load_sales() -> pd.DataFrame:
    raw = pd.read_csv(CSV_PATH, sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
    df = raw.copy()
    for col in ["id_venda", "id_pedido", "dia_semana_num", "tamanho_num"]:
        df[col] = pd.to_numeric(df[col]).astype(int)
    df["quantidade"] = to_number(df["quantidade"])
    df["preco_unitario"] = to_number(df["preco_unitario"])
    df["preco_total"] = to_number(df["preco_total"])
    df["date"] = pd.to_datetime(df["data_pedido"], format="%d/%m/%Y")
    df["hour"] = pd.to_datetime(df["hora_pedido"], format="%H:%M:%S").dt.hour

    missing_qty = df["quantidade"].isna()
    implied_one = missing_qty & (df["preco_total"].round(2) == df["preco_unitario"].round(2))
    df["quantity_fixed"] = df["quantidade"].where(~implied_one, 1)
    return df


def num(value: float, decimals: int = 0) -> str:
    """Formata número no padrão brasileiro (1.234 ou 61,2), arredondando 'meio para cima' (60,05 -> 60,1).
    Os valores chegam aqui com 4 casas guardadas nos JSON, para o arredondamento acontecer uma vez só."""
    rounded = Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return f"{rounded:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def brl(value: float, decimals: int = 2) -> str:
    """Formata dinheiro no padrão brasileiro: R$ 1.234,56."""
    return f"R$ {num(value, decimals)}"


def date_br(ts) -> str:
    return pd.Timestamp(ts).strftime("%d/%m/%Y")
