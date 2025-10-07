import pandas as pd
import matplotlib.pyplot as plt
import glob
import os
import numpy as np

# Pasta onde estão os CSVs
pasta = "output_groups"

# Pega todos os arquivos CSV da pasta e ordena alfabeticamente
arquivos = sorted(glob.glob(os.path.join(pasta, "*.csv")))

for arquivo in arquivos:
    print(f"Processando: {arquivo}")
    
    # Lê o CSV sem cabeçalho
    df = pd.read_csv(arquivo, header=None)

    # Converte valores "0x.." para decimal com segurança
    for col in df.columns:
        df[col] = df[col].apply(
            lambda x: int(str(x), 16) if pd.notna(x) and str(x).startswith("0x") else 0
        )

    # Combinar os valores dois a dois em inteiros de 16 bits (big endian)
    new_cols = []
    for i in range(0, len(df.columns), 2):
        if i + 1 < len(df.columns):
            high = df[i].values.astype(np.int64)
            low = df[i+1].values.astype(np.int64)
            combined = (high << 8) | low
            combined = pd.Series(combined, name=f"Pair_{i//2}")
            new_cols.append(combined)
        else:
            new_cols.append(df[i].rename(f"Pair_{i//2}_single"))

    df_combined = pd.concat(new_cols, axis=1)

    # Plota todas as colunas combinadas
    ax = df_combined.plot(
        linewidth=0.8,
        alpha=0.9,
        legend=True,
        title=f"Valores 16-bit - {os.path.basename(arquivo)}"
    )
    plt.xlabel("Linha")
    plt.ylabel("Valor (16-bit)")
    plt.grid(True, linestyle="--", alpha=0.5)

    # Interatividade: clicar na legenda para destacar/alternar curva
    leg = ax.get_legend()
    lines = ax.get_lines()
