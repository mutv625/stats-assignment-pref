# C:\Users\mutv6\Desktop\Stats\sample\birthrate_2023.csv の 2行目（北海道）から最後までを処理して、
# area_code (1~47), value, unit の形式で出力する

import pandas as pd
from pathlib import Path

input_2023 = Path("sample/birthrate_2023.csv")
# output_2023 = Path("sample/table_birthrate_2023.csv")

input_2013 = Path("sample/birthrate_2013.csv")
output_delta = Path("sample/table_birthrate_delta.csv")

# ヘッダーを読み込む
df_2023 = pd.read_csv(input_2023)
df_2013 = pd.read_csv(input_2013)

# 「全国」を除き、北海道以降のデータを処理
df_2023 = df_2023[df_2023["地域"] != "全国"].reset_index(drop=True)
df_2013 = df_2013[df_2013["地域"] != "全国"].reset_index(drop=True)

# インデックス + 1 を area_code とする（北海道から1になる）
df_2023["area_code"] = df_2023.index + 1
df_2013["area_code"] = df_2013.index + 1

df_delta = pd.DataFrame({
    "area_code": df_2023["area_code"],
    "value": round((df_2023["A4103_合計特殊出生率【‐】"] - df_2013["A4103_合計特殊出生率【‐】"]), 2),   # 小数第2位まで表示
    "unit": "-"  # 出生率の単位は「-」（無次元）
})

# 必要な列だけを抽出
# value: 出生率の値, unit: 単位（通常は「-」）
output_2023_df = pd.DataFrame({
    "area_code": df_2023["area_code"].astype(int),
    "value": df_2023["A4103_合計特殊出生率【‐】"],
    "unit": "-"  # 出生率の単位は「-」（無次元）
})

# 出力ディレクトリを作成
output_dir = Path("sample")
output_dir.mkdir(exist_ok=True)

# CSVファイルに出力
output_2023_df.to_csv(output_dir / "table_birthrate_2023.csv", index=False)
df_delta.to_csv(output_dir / "table_birthrate_delta.csv", index=False)