import os
from dotenv import load_dotenv

import httpx

import csv
import re
import shutil


def sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    return name.rstrip(" .")

load_dotenv()
app_id = os.getenv("APP_ID")

def extract_stat_from_id(stat_id: str, out_parent_dir: str, title: str):
    table_inf_id = stat_id

    # リクエスト送信
    stat_req_url = f"http://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsData?"

    stat_req_url += f"appId={app_id}"
    stat_req_url += f"&statsDataId={table_inf_id}"


    res_raw = httpx.get(stat_req_url, timeout=None)
    # print(f"Request URI: {stat_req_url}")
    # print(f"Response: {res_raw}")
    # print(f"Response Text: {res_raw.text}")

    # 統計IDごとフォルダ作成
    output_dir = f"{out_parent_dir}/table_{table_inf_id}"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 全データ出力
    with open(f"{output_dir}/_all_res.csv", "w", newline="", encoding="utf-8") as f:
        f.write(res_raw.text)

    # メタデータを保存
    metadata_dict = [["KEY", "VALUE"]]
    resl = list(csv.reader(res_raw.text.splitlines()))

    value_line_index = -1

    # STATISTICS_NAME などのメタデータを抽出してCSVに書き込む
    stat_name = ""

    for i in range(len(resl)):
        row = resl[i]
        if row and row[0] == "STATISTICS_NAME":
            metadata_dict.append(row)
            for k in range(1, len(row)):
                if row[k]:
                    stat_name += row[k]
        elif row and row[0] == "TITLE_SPEC":
            metadata_dict.append(row)
            for k in range(1, len(row)):
                if row[k]:
                    stat_name += row[k]
        elif row and row[0] == "VALUE":
            value_line_index = i
            break

    # print(f"Value line index: {value_line_index}")
    # print(f"{resl[value_line_index]}")

    # # "VALUE" の行以下がデータを含む部分
    # print(f"Data Header: {resl[value_line_index + 1]}")

    # 列の特定
    # catNN_code の特定
    catcode_col_index = []

    for c in range(len(resl[value_line_index + 1])):
        col = resl[value_line_index + 1][c]
        if col and col.lower().startswith("cat"):
            catcode_col_index.append(c)

    # area_code , value, unit の行特定
    area_code_col_index = -1
    value_col_index = -1
    unit_col_index = -1

    area_code_mode = "area_code"    # デフォルト

    for c in range(len(resl[value_line_index + 1])):
        col = resl[value_line_index + 1][c]
        if col and col.lower() == "area_code":
            area_code_col_index = c
        elif col and col.lower() == "value":
            value_col_index = c
        elif col and col.lower() == "unit":
            unit_col_index = c


    if area_code_col_index == -1:
        # ! 特例を処理
        EX_area_code_mode = "二次医療圏"
        for c in range(len(resl[value_line_index + 1])):
            col = resl[value_line_index + 1][c]
            if col and col.lower() == EX_area_code_mode.lower():
                area_code_col_index = c
                area_code_mode = EX_area_code_mode
                break

        EX_area_code_mode = "cat02_code"
        if len(catcode_col_index) == 2 and (resl[value_line_index + 3][catcode_col_index[1]] == "00110" or resl[value_line_index + 3][catcode_col_index[1]] == "00120"):
            area_code_col_index = catcode_col_index[1]
            area_code_mode = EX_area_code_mode


    if area_code_col_index == -1:
        print(f"ID = {stat_id} >> Header Exception")
        print(f"\t{resl[value_line_index + 1]}")
        for k in range(3):
            print(f"\t\t{resl[value_line_index + 2 + k]}")
        
        # # このフォルダを削除
        shutil.rmtree(output_dir)
        return

    # print(f"Catcode column index: {catcode_col_index}")
    # for c in catcode_col_index:
    #     print(f"\tCatcode column: {c} ({resl[value_line_index + 1][c]})")

    # 解析開始
    current_catcode = []
    current_unit = ""

    buf = [["area_code", "value", "unit"]]

    for l in range(value_line_index + 2, len(resl)):
        curl = resl[l]
        # その行の cat_code と 現在を比較
        catcode = []
        for c in catcode_col_index:
            catcode.append(curl[c])

        # ! 特例
        if area_code_mode == "二次医療圏" or area_code_mode == "cat02_code":  # 最後の cat_code は無効
            catcode = catcode[0:len(catcode)-1]

        # cat_code が変わる or 最後まで到達したら current_cat_code, current_unit を更新
        if catcode != current_catcode or l == len(resl):
            # print(f"Catcode changed: {current_catcode} >> {catcode} at line {l}")

            # ファイルに出力し buf をリセット
            if len(buf) > 4:  # ヘッダー以外にある程度データがある場合のみ出力
                output_file = f"{output_dir}/catcode_{'_'.join(current_catcode)}.csv"
                with open(output_file, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerows(buf)
                # print(f"Output written to: {output_file}")
                buf = [["area_code", "value", "unit"]]
            
            current_catcode = catcode
            current_unit = ""
            if unit_col_index != -1:
                current_unit = curl[unit_col_index]
                # print(f"Unit updated: {current_unit}")

        # その行の area_code, value, unit を取得
        read_cur_area_code = curl[area_code_col_index]
        cur_area_code = read_cur_area_code

        # ! 特例 area_code を都道府県別に処理
        if area_code_mode == "area_code":
            if int(read_cur_area_code) % 1000 == 0 and int(read_cur_area_code) != 0:
                cur_area_code = int(read_cur_area_code) // 1000
            else:
                continue
        elif area_code_mode == "二次医療圏":    # "01　　北海道" の形
            mch = re.match(r'^(\d{2})[\s\u3000]+.+$', read_cur_area_code)
            if bool(mch):
                cur_area_code = int(mch.group(1))
            else:
                continue
        elif area_code_mode == "cat02_code":
            cur_area_code = int(read_cur_area_code) // 10 - 10
            if cur_area_code <= 0 or cur_area_code > 47:
                continue

        cur_value = curl[value_col_index]
        cur_unit = ""
        if unit_col_index != -1:
            cur_unit = curl[unit_col_index]
            if cur_unit != current_unit:
                print(f"ID = {stat_id} >> Unit Violation")
                print(f"{cur_unit} != {current_unit} (at line {l})")
                current_unit = cur_unit
            
        buf.append([cur_area_code, cur_value, cur_unit])



    safe_title = sanitize_filename(title)
    with open(f"{output_dir}/_meta_{safe_title}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(metadata_dict)


from concurrent.futures import ThreadPoolExecutor, as_completed

# CSV を読み込み（9行目以降のデータを使用）
csv_file = "output/list/simple_stats_list.csv"

stat_ids = []
titles = []

with open(csv_file, "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    for i, row in enumerate(reader):
        if i < 9:
            continue

        if row[0] not in stat_ids:
            stat_ids.append(row[0])
            titles.append(row[18])

print(f"Total records to process: {len(stat_ids)}")

# 親出力ディレクトリ
out_parent_dir = "output/tables_2023"

# 並列処理用のタスク関数
def process_stat(stat_id, title):
    # try:
    #     extract_stat_from_id(stat_id, out_parent_dir, title)
    #     return f"✓ {stat_id}: {title[:50]}"
    # except Exception as e:
    #     return f"✗ {stat_id}: {str(e)}"
    print(f"Processing {stat_id}")
    extract_stat_from_id(stat_id, out_parent_dir, title)

# ThreadPoolExecutor で並列処理（I/O待機が多いため）
max_workers = 64  # 同時並行数
with ThreadPoolExecutor(max_workers=max_workers) as executor:
    futures = [
        executor.submit(process_stat, stat_id, title)
        for stat_id, title in zip(stat_ids, titles)
    ]
    
    # 完了順に結果を表示
    for i, future in enumerate(as_completed(futures), 1):
        result = future.result()
        print(f"[{i}/{len(futures)}] {result}")

print("\n処理完了")
