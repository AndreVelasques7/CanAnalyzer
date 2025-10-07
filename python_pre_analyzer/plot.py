# import pandas as pd
# import matplotlib.pyplot as plt
# import glob
# import os
# import numpy as np

# # Pasta onde estão os CSVs
# pasta = "output_groups"

# # Pega todos os arquivos CSV da pasta
# arquivos = sorted(glob.glob(os.path.join(pasta, "*.csv")))

# for arquivo in arquivos:
#     print(f"Processando: {arquivo}")
    
#     # Lê o CSV sem cabeçalho
#     df = pd.read_csv(arquivo, header=None)

#     # Converte os valores "0x.." para inteiro decimal
#     for col in df.columns:
#         print(f"Linha: {col}")
#         df[col] = df[col].apply(lambda x: int(str(x), 16))

#     # Plota todas as colunas com linhas finas
#     ax = df.plot(
#         linewidth=0.8,      # linhas finas
#         alpha=0.9,          # um pouco de transparência
#         legend=True,
#         title=f"Valores - {os.path.basename(arquivo)}"
#     )

#     # Plota todas as colunas combinadas
#     # ax = df_combined.plot(
#     #     linewidth=0.8,
#     #     alpha=0.9,
#     #     legend=True,
#     #     title=f"Valores 16-bit - {os.path.basename(arquivo)}"
#     # )
#     plt.xlabel("Linha")
#     plt.ylabel("Valor (decimal)")
#     plt.grid(True, linestyle="--", alpha=0.5)

#     # Interatividade: clicar na legenda para destacar curva
#     leg = ax.get_legend()
#     lines = ax.get_lines()

#     for legline, origline in zip(leg.get_lines(), lines):
#         legline.set_picker(True)
#         legline._linked_line = origline

#     def on_pick(event):
#         legline = event.artist
#         origline = legline._linked_line

#         max_zorder = max([l.get_zorder() for l in lines])
#         origline.set_zorder(max_zorder + 1)

#         for l in lines:
#             l.set_alpha(0.2)
#         origline.set_alpha(1.0)

#         ax.figure.canvas.draw()

#     plt.gcf().canvas.mpl_connect("pick_event", on_pick)
#     plt.show()



import pandas as pd
import matplotlib.pyplot as plt
import glob
import os
import numpy as np

# Pasta onde estão os CSVs
pasta = "output_groups"

# Pasta para salvar os gráficos
saida = "plots_output"
os.makedirs(saida, exist_ok=True)

# Pega todos os arquivos CSV da pasta
arquivos = sorted(glob.glob(os.path.join(pasta, "*.csv")))

for arquivo in arquivos:
    print(f"Processando: {arquivo}")
    
    # Lê o CSV sem cabeçalho
    df = pd.read_csv(arquivo, header=None)

    # Converte os valores "0x.." para inteiro decimal
    for col in df.columns:
        df[col] = df[col].apply(lambda x: int(str(x), 16))

    # Número de subplots: no máximo 8
    n_cols = min(len(df.columns), 8)

    fig, axes = plt.subplots(2, 4, figsize=(16, 8))
    axes = axes.flatten()

    for i in range(n_cols):
        axes[i].plot(df.index, df[i], linewidth=0.8, alpha=0.9, label=f"Col {i}")
        axes[i].set_title(f"Coluna {i}")
        axes[i].set_xlabel("Linha")
        axes[i].set_ylabel("Valor (decimal)")
        axes[i].grid(True, linestyle="--", alpha=0.5)
        axes[i].legend()

    # Desliga eixos extras se houver menos de 8 colunas
    for j in range(n_cols, 8):
        axes[j].axis("off")

    fig.suptitle(f"Valores - {os.path.basename(arquivo)}", fontsize=14)
    plt.tight_layout()
    plt.show()

    # Salva a figura
    # nome_img = os.path.splitext(os.path.basename(arquivo))[0] + ".png"
    # caminho_img = os.path.join(saida, nome_img)
    # plt.savefig(caminho_img, dpi=150)
    # plt.close(fig)  # fecha para não acumular na memória


