# import csv
# import os
# from collections import defaultdict

# def process_file(input_file, output_dir):
#     groups = defaultdict(list)

#     # Read and tokenize lines
#     with open(input_file, "r") as f:
#         for line in f:
#             tokens = line.strip().split()
#             if not tokens:
#                 continue
#             try:
#                 nums = [int(tok, 16) for tok in tokens]
#                 groups[nums[0]].append(nums)
#             except ValueError:
#                 print(f"Skipping invalid line: {line.strip()}")

#     # Create output directory if it doesn't exist
#     os.makedirs(output_dir, exist_ok=True)

#     # Write one CSV per group
#     for key, rows in groups.items():
#         filename = os.path.join(output_dir, f"group_0x{key:X}.csv")
#         with open(filename, "w", newline="") as f:
#             writer = csv.writer(f)
#             for arr in rows:
#                 writer.writerow([f"0x{n:X}" for n in arr[1:]])

#     print(f"Generated {len(groups)} CSV files in '{output_dir}'.")


# if __name__ == "__main__":
#     process_file("montana.txt", "output_groups")


import csv
import os
import re
from collections import defaultdict

def process_file(input_file, output_dir):
    frames = defaultdict(list)

    with open(input_file, "r") as f:
        for line in f:
            # Remove sequências ANSI
            clean = re.sub(r"\x1b\[[0-9;]*m", "", line)

            # Captura o ID do frame (ex.: 00000391)
            match = re.search(r"\b([0-9A-Fa-f]{8})\b", clean)
            if not match:
                continue
            frame_id = match.group(1)

           # Extrai apenas os bytes hexadecimais de 2 dígitos
            tokens = re.findall(r"\b[0-9A-Fa-f]{2}\b", clean)

            if not tokens:
                continue

            # Filtra somente tokens válidos e converte
            nums = []
            for tok in tokens:
                try:
                    nums.append(int(tok, 16))
                except ValueError:
                    # ignora qualquer lixo
                    continue

            if nums:
                frames[frame_id].append(nums)

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Write one CSV per group
    for key in sorted(frames.keys()):
        rows = frames[key]
        filename = os.path.join(output_dir, f"group_0x{key}.csv")
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            for arr in rows:
                writer.writerow([f"0x{n:02X}" for n in arr])

    print(f"Generated {len(frames)} CSV files + summary in '{output_dir}'.")


if __name__ == "__main__":
    process_file("/Users/ricardo.gurgel/Documents/Turbi/projetos/sandbox/montanarefuel.txt", "output_groups")

# import csv
# import os
# import re
# from collections import defaultdict

# def process_file(input_file, output_dir):
#     groups = defaultdict(list)

#     with open(input_file, "r") as f:
#         for line in f:
#             # Remove sequências ANSI (ex.: \x1b[0;32m)
#             clean = re.sub(r"\x1b\[[0-9;]*m", "", line)

#             # Extrai apenas bytes hexadecimais (dois dígitos, 00-FF)
#             tokens = re.findall(r"\b[0-9A-Fa-f]{2}\b", clean)

#             if not tokens:
#                 continue

#             try:
#                 nums = [int(tok, 16) for tok in tokens]
#                 groups[nums[0]].append(nums)
#             except ValueError:
#                 print(f"Skipping invalid line: {line.strip()}")

#     os.makedirs(output_dir, exist_ok=True)

#     summary_rows = []

#     for key in sorted(groups.keys()):
#         rows = groups[key]
#         filename = os.path.join(output_dir, f"group_0x{key:02X}.csv")
#         with open(filename, "w", newline="") as f:
#             writer = csv.writer(f)
#             for arr in rows:
#                 writer.writerow([f"0x{n:02X}" for n in arr[1:]])
#         # salva a primeira linha sem o identificador
#         summary_rows.append([f"0x{n:02X}" for n in rows[0][1:]])

#     summary_file = os.path.join(output_dir, "summary_first_rows.csv")
#     with open(summary_file, "w", newline="") as f:
#         writer = csv.writer(f)
#         max_len = max(len(r) for r in summary_rows)
#         header = [f"Byte{i}" for i in range(1, max_len + 1)]
#         writer.writerow(header)
#         writer.writerows(summary_rows)

#     print(f"Generated {len(groups)} CSV files + summary in '{output_dir}'.")

# if __name__ == "__main__":
#     process_file(
#         "/Users/ricardo.gurgel/Documents/Turbi/projetos/sandbox/creta.log",
#         "output_groups"
#     )
