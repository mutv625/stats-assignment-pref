import os
from dotenv import load_dotenv
import json
import httpx

load_dotenv()
app_id = os.getenv("APP_ID")

print(f"APP_ID: {app_id}")


req_uri = f"http://api.e-stat.go.jp/rest/3.0/app/getSimpleStatsList?"

req_uri += f"appId={app_id}"
req_uri += f"&surveyYears=2023"
# req_uri += f"&collectArea=2"
# req_uri += f"&statsNameList=Y"

print(f"Request URI: {req_uri}")
resp_stat = httpx.get(req_uri, timeout=None)
print(f"Response: {resp_stat}")
# print(f"Response Text: {resp_stat.text}")

output_file = "output/list/simple_stats_list.csv"

if not os.path.exists(os.path.dirname(output_file)):
    os.makedirs(os.path.dirname(output_file))
with open(output_file, "w", newline="", encoding="utf-8") as f:
    f.write(resp_stat.text)