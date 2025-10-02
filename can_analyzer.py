#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analisador de logs CAN (formato texto do seu exemplo).
- Faz o parse das linhas (timestamp, can_id, payload).
- Gera sumário por can_id (contagem, primeiro/último timestamp, período).
- Mede mudança por byte (contagem de trocas entre frames consecutivos do mesmo ID, variância, valores únicos).
- Destaca os bytes que mais mudam por can_id (útil para engenharia reversa).
- Mostra um exemplo detalhado para um ID-alvo (ex.: 00000185), se existir no log.

Requisitos: pandas, numpy
"""

import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd


LOG_FILE = "montana.txt"                 # caminho do arquivo
TARGET_ID = "00000185"                   # ID para exemplo detalhado (ajuste se quiser)
SHOW_TOP_IDS = 20                        # quantos IDs mostrar no sumário
MAX_PREVIEW_ROWS = 10                    # quantas linhas de exemplo imprimir


def strip_ansi(s: str) -> str:
    """Remove sequências ANSI (cores) de uma string."""
    # padrão comum de escape ANSI: \x1b[ ... m
    return re.sub(r"\x1B\[[0-9;]*[A-Za-z]", "", s)


def parse_can_log(file_path: str | Path) -> pd.DataFrame:
    """
    Faz parse do log. Retorna DataFrame com:
      - timestamp_ms (int)
      - can_id (str, 8 hex)
      - data_bytes (list[int])
      - data_len (int)
    """
    line_re = re.compile(r"I \((\d+)\).*?: ([0-9A-F]{8}): ((?:[0-9A-F]{2} ?)+)")
    registros = []

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = strip_ansi(raw).strip()
            m = line_re.search(line)
            if not m:
                continue
            ts = int(m.group(1))
            can_id = m.group(2)
            data_hex = m.group(3).strip().split()
            try:
                data_bytes = [int(b, 16) for b in data_hex]
            except ValueError:
                # pulo se a linha tiver lixo
                continue
            registros.append(
                {
                    "timestamp_ms": ts,
                    "can_id": can_id,
                    "data_bytes": data_bytes,
                    "data_len": len(data_bytes),
                }
            )

    df = pd.DataFrame(registros)
    if df.empty:
        return df

    # ordena cronologicamente por ID
    df = df.sort_values(["can_id", "timestamp_ms"], kind="stable").reset_index(drop=True)
    return df


def percent_0_255(x: int) -> float:
    """Converte byte (0..255) para % (0..100). Útil para inspeção rápida."""
    return (x / 255.0) * 100.0


def expand_bytes_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Expande data_bytes em colunas b0, b1, ..., bN (N = tamanho máximo observado).
    Preenche com NaN onde faltar.
    """
    if df.empty:
        return df

    max_len = int(df["data_len"].max())
    # cria colunas b0..b{max_len-1}
    for i in range(max_len):
        df[f"b{i}"] = df["data_bytes"].apply(lambda arr, i=i: arr[i] if i < len(arr) else np.nan)

    return df


def summarize_by_can_id(df: pd.DataFrame) -> pd.DataFrame:
    """
    Sumário geral por can_id:
      - mensagens
      - primeiro_ts, ultimo_ts, intervalo_ms
      - data_len_min, data_len_max (tamanho do payload observado)
    """
    if df.empty:
        return df

    summary = (
        df.groupby("can_id", as_index=False)
          .agg(
              mensagens=("can_id", "count"),
              primeiro_ts=("timestamp_ms", "min"),
              ultimo_ts=("timestamp_ms", "max"),
              data_len_min=("data_len", "min"),
              data_len_max=("data_len", "max"),
          )
    )
    summary["intervalo_ms"] = summary["ultimo_ts"] - summary["primeiro_ts"]
    summary = summary.sort_values(["mensagens", "intervalo_ms"], ascending=[False, False])
    return summary


def byte_change_stats(df: pd.DataFrame) -> pd.DataFrame:
    """
    Para cada can_id e cada posição de byte (b0..bN):
      - changes: número de vezes em que o valor mudou (comparando frames consecutivos do mesmo ID)
      - unique_values: quantos valores distintos apareceram
      - variance: variância dos valores (ignora NaN)
      - min, max: valor mínimo/máximo observado
    Retorna DataFrame: [can_id, byte_idx, changes, unique_values, variance, min, max]
    """
    if df.empty:
        return df

    # Garante expansão de colunas b0..bN
    df = expand_bytes_columns(df.copy())
    max_len = int(df["data_len"].max())
    rows = []

    for can_id, g in df.groupby("can_id", sort=False):
        # g já está ordenado por timestamp_ms (garantido em parse + sort)
        for i in range(max_len):
            col = f"b{i}"
            series = g[col].dropna()
            if series.empty:
                continue

            # mudanças: conta quantas vezes valor muda vs. anterior
            # (para isso, checa deslocamento)
            s = g[col]  # mantém NaN onde não há byte
            changes = int(np.nansum((s != s.shift(1)).astype(float)))  # conta transições, incluindo 1ª
            if not pd.isna(s.iloc[0]):
                changes = max(0, changes - 1)  # ignora a "mudança" do primeiro elemento

            unique_values = int(series.nunique(dropna=True))
            variance = float(series.astype(float).var(ddof=0)) if len(series) > 1 else 0.0
            vmin = int(series.min())
            vmax = int(series.max())

            rows.append(
                {
                    "can_id": can_id,
                    "byte_idx": i,
                    "changes": changes,
                    "unique_values": unique_values,
                    "variance": variance,
                    "min": vmin,
                    "max": vmax,
                }
            )

    out = pd.DataFrame(rows)
    # ordena por maior número de mudanças e, em empate, maior variância
    out = out.sort_values(["can_id", "changes", "variance"], ascending=[True, False, False], kind="stable")
    return out


def highlight_changes(df: pd.DataFrame, can_id: str) -> pd.DataFrame:
    """
    Para um can_id específico, retorna linhas onde houve mudança em qualquer byte,
    com colunas extras:
      - changed_bytes: lista de índices de bytes que mudaram vs o frame anterior
      - changed_count: total de bytes que mudaram nesse frame
    """
    g = df[df["can_id"] == can_id].copy()
    if g.empty:
        return g

    g = expand_bytes_columns(g)
    max_len = int(g["data_len"].max())

    changed_cols = []
    for i in range(max_len):
        col = f"b{i}"
        changed = (g[col] != g[col].shift(1)) & g[col].notna()
        changed_cols.append(changed.rename(f"chg_b{i}"))

    chg_df = pd.concat(changed_cols, axis=1)
    g = pd.concat([g, chg_df], axis=1)

    # lista de bytes que mudaram por linha
    chg_cols = [f"chg_b{i}" for i in range(max_len)]
    g["changed_bytes"] = g[chg_cols].apply(lambda r: [i for i, v in enumerate(r.values) if bool(v)], axis=1)
    g["changed_count"] = g["changed_bytes"].apply(len)

    # mantém apenas frames onde houve alguma mudança (descarta o 1º frame sem referência)
    g = g[g["changed_count"] > 0]

    # ordena por maior quantidade de mudanças para destacar eventos mais “ricos”
    g = g.sort_values(["changed_count", "timestamp_ms"], ascending=[False, True], kind="stable")
    return g


def print_with_limits(df: pd.DataFrame, max_rows: int = MAX_PREVIEW_ROWS, title: str | None = None):
    if title:
        print(f"\n=== {title} ===")
    if df.empty:
        print("(vazio)")
        return
    with pd.option_context("display.max_rows", max_rows,
                           "display.max_columns", None,
                           "display.max_colwidth", 200,
                           "display.width", 200):
        print(df.head(max_rows))


def main():
    path = Path(LOG_FILE)
    if not path.exists():
        print(f"Arquivo não encontrado: {path.resolve()}", file=sys.stderr)
        sys.exit(1)

    print(f"Lendo: {path.resolve()}")
    df = parse_can_log(path)
    if df.empty:
        print("Nenhuma linha válida encontrada.")
        sys.exit(0)

    # Expande bytes para facilitar operações downstream
    df_exp = expand_bytes_columns(df.copy())

    # ----- Sumário por can_id -----
    summary = summarize_by_can_id(df_exp)
    print_with_limits(summary, SHOW_TOP_IDS, "Sumário por can_id (top)")

    # ----- Estatísticas de mudança por byte -----
    stats = byte_change_stats(df_exp)
    print_with_limits(stats, 30, "Bytes que mais mudam por can_id (top 30 linhas)")

    # ----- Destaque de mudanças para um ID-alvo -----
    if TARGET_ID in df_exp["can_id"].unique():
        chg = highlight_changes(df_exp, TARGET_ID)

        # Constrói colunas percentuais (0..100) para inspeção rápida (apenas para o exemplo)
        max_len = int(df_exp["data_len"].max())
        for i in range(max_len):
            col = f"b{i}"
            pcol = f"b{i}_pct"
            if col in chg.columns:
                chg[pcol] = chg[col].astype(float).apply(lambda v: np.nan if np.isnan(v) else percent_0_255(int(v)))

        # Ordena cronologicamente para ver a evolução (apesar do sort por changed_count acima)
        chg = chg.sort_values("timestamp_ms", kind="stable")

        cols_to_show = ["timestamp_ms", "can_id", "changed_count", "changed_bytes"]
        # adiciona primeiras colunas b0..b7 se existirem
        for i in range(min(8, max_len)):
            cols_to_show.append(f"b{i}")
        print_with_limits(chg[cols_to_show], 20, f"Mudanças detalhadas para {TARGET_ID}")

    else:
        print(f"\n(ID-alvo {TARGET_ID} não encontrado no log; ajuste TARGET_ID no cabeçalho do script.)")

    # ----- Opcional: salvar CSVs -----
    summary.to_csv("can_summary_by_id.csv", index=False)
    stats.to_csv("can_byte_change_stats.csv", index=False)
    print("\nArquivos salvos: can_summary_by_id.csv, can_byte_change_stats.csv")


if __name__ == "__main__":
    main()
