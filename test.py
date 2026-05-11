import httpx


indicator_code = "0101010400000010010"
year = 2023

stat_uri = f"https://dashboard.e-stat.go.jp/api/1.0/Csv/getData?"
stat_uri += f"IndicatorCode={indicator_code}"
stat_uri += "&ParentRegionCode=00000"

stat_arg = f"&Time={year}CY00"
stat_res = httpx.get(stat_uri + stat_arg)
print(stat_res.text)