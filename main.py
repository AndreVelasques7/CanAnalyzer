import re
import pandas as pd

def parse_can_log(file_path):
    # Regex para capturar timestamp, ID e bytes
    line_re = re.compile(r"I \((\d+)\).*?: ([0-9A-F]{8}): ((?:[0-9A-F]{2} ?)+)")

    registros = []

    with open(file_path, "r") as f:
        for line in f:
            match = line_re.search(line)
            if match:
                timestamp = int(match.group(1))  # tempo em ms
                can_id = match.group(2)          # identificador da mensagem
                data_hex = match.group(3).strip().split()
                data_bytes = [int(b, 16) for b in data_hex]

                registros.append({
                    "timestamp_ms": timestamp,
                    "can_id": can_id,
                    "raw_hex": data_hex,
                    "data_bytes": data_bytes
                })

    return pd.DataFrame(registros)

# Lê o arquivo
df = parse_can_log("montana.txt")

# Resumo por can_id
summary = (
    df.groupby("can_id")
      .agg(
          mensagens=("can_id", "count"),
          primeiro_ts=("timestamp_ms", "min"),
          ultimo_ts=("timestamp_ms", "max")
      )
      .reset_index()
      .sort_values("mensagens", ascending=False)
)

print(summary.head(20))  # mostra os 20 IDs mais frequentes
