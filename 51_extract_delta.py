import httpx
import csv
import os

import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

# * https://dashboard.e-stat.go.jp/static/api を参照
req_uri = "https://dashboard.e-stat.go.jp/api/1.0/Csv/getIndicatorInfo?"

req_uri += "Time=2013CY00"
req_uri += "&RegionalRank=3"

res_raw = httpx.get(req_uri)
# print(res_raw.text)

# csvに書き出し
output_file = "output_delta/indicator_info.csv"

if not os.path.exists(os.path.dirname(output_file)):
    os.makedirs(os.path.dirname(output_file))
with open(output_file, "w", newline="", encoding="utf-8") as f:
    f.write(res_raw.text)

res = list(csv.reader(res_raw.text.splitlines()))
# print(res)

# 22行目から統計系列一覧
# for i in range(22, len(res)):
#     print(res[i][0], res[i][1])

def extract_stat_from_id_dashboard(indicator_code: str, year: str, out_parent_dir: str):

    stat_uri = f"https://dashboard.e-stat.go.jp/api/1.0/Csv/getData?"
    stat_uri += f"IndicatorCode={indicator_code}"
    stat_uri += "&ParentRegionCode=00000"

    stat_arg = f"&Time={year}CY00"
    stat_res = httpx.get(stat_uri + stat_arg)
    # print(stat_res.text)

    # データ加工
    # indicatorCdから始まる行を探し、その行がヘッダー、以降がデータ

    csv_list = list(csv.reader(stat_res.text.splitlines()))
    header_index = -1

    for j in range(len(csv_list)):
        if "indicatorCd" in csv_list[j]:
            header_index = j
            break

    if header_index == -1:
        print(f"Header not found in response for {indicator_code}")
        if not os.path.exists(f"{out_parent_dir}/errors"):
            os.makedirs(f"{out_parent_dir}/errors")
        with open(f"{out_parent_dir}/errors/error_1_{indicator_code}_{year}.csv", "w", encoding="utf-8") as f:
            f.write(stat_res.text)
        return

    regionCd_index = -1
    value_index = -1

    for c in range(len(csv_list[header_index])):
        if csv_list[header_index][c] == "regionCd":
            regionCd_index = c
        elif csv_list[header_index][c] == "value":
            value_index = c
    
    if regionCd_index == -1 or value_index == -1:
        print(f"Required columns not found in header for {indicator_code}")
        if not os.path.exists(f"{out_parent_dir}/errors"):
            os.makedirs(f"{out_parent_dir}/errors")
        with open(f"{out_parent_dir}/errors/error_2_{indicator_code}_{year}.csv", "w", encoding="utf-8") as f:
            f.write(stat_res.text)
        return

    # 抽出
    extracted_data = [["area_code", "value"]]
    for j in range(header_index + 1, len(csv_list)):
        row = csv_list[j]
        if len(row) > max(regionCd_index, value_index):
            if row[regionCd_index].isdigit() and row[value_index].replace(".", "", 1).isdigit() and int(row[regionCd_index]) >= 1000 and int(row[regionCd_index]) <= 47000 and int(row[regionCd_index]) % 1000 == 0:
                extracted_data.append([int(row[regionCd_index]) // 1000, row[value_index]])
        else:
            print(f"Skipping malformed row {j} for {indicator_code}: {row}")

    if len(extracted_data) <= 25:
        print(f"Warning: Only {len(extracted_data) - 1} data rows extracted for {indicator_code}")


    output_dir = f"{out_parent_dir}/tables_delta/table_{indicator_code}"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    with open(f"{output_dir}/{year}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(extracted_data)

def run_all_parallel(start_index=22, year="2013", out_parent_dir="output_delta", max_workers=32):
    indices = list(range(start_index, len(res)))
    with ThreadPoolExecutor(max_workers=max_workers) as exe:
        future_to_i = {exe.submit(extract_stat_from_id_dashboard, res[i][0], year, out_parent_dir): i for i in indices}
        for fut in as_completed(future_to_i):
            i = future_to_i[fut]
            try:
                fut.result()
                print(f"Completed i = {i} / {len(res)}: {res[i][0]} - {res[i][1]}")
            except Exception as e:
                print(f"Error processing i = {i} ({res[i][0]}): {e}")


run_all_parallel(start_index=22, year="2023", out_parent_dir="output_delta", max_workers=32)
