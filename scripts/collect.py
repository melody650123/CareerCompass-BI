"""Collect public TaiwanJobs XML and the official occupation CSV."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TAIPEI = timezone(timedelta(hours=8))
JOBS = "https://free.taiwanjobs.gov.tw/webservice_taipei/Webservice.ashx"
OCCUPATIONS = "https://apiservice.mol.gov.tw/OdService/download/A17020000J-000035-Ej4"
DISTRICTS = {
    "01": {"104": "臺北市中山區", "106": "臺北市大安區", "110": "臺北市信義區",
           "114": "臺北市內湖區", "115": "臺北市南港區"},
    "31": {"220": "新北市板橋區", "231": "新北市新店區", "235": "新北市中和區",
           "242": "新北市新莊區", "221": "新北市汐止區"},
    "33": {"320": "桃園市中壢區", "330": "桃園市桃園區", "333": "桃園市龜山區"},
    "12": {"300": "新竹市"},
    "34": {"302": "新竹縣竹北市", "310": "新竹縣竹東鎮"},
}
CODES = ("050313", "080190", "080202", "080203", "080301", "080302", "080304", "080305")
LIMIT = 1000


def parse_jobs(payload):
    # The agency appends full-width parenthesized labels to the XML tag names.
    # Normalize markup only, leaving CDATA and the persisted bytes untouched.
    parts = re.split(r"(<!\[CDATA\[.*?\]\]>)", payload.decode("utf-8-sig"), flags=re.S)
    for index in range(0, len(parts), 2):
        parts[index] = re.sub(r"(<\/?[A-Z][A-Z0-9_]*)(?:（[^<>]+?）)(>)", r"\1\2", parts[index])
    root = ET.fromstring("".join(parts))
    if root.tag != "DataList" or any(node.tag != "Data" for node in root):
        raise ValueError("Unexpected TaiwanJobs response")
    rows = [{field.tag: field.text or "" for field in item} for item in root]
    if any(not {"OCCU_DESC", "CJOB2_COUNT", "CITYNAME", "URL_QUERY"} <= row.keys() for row in rows):
        raise ValueError("Missing expected job fields")
    return rows


def download(url):
    result = subprocess.run(
        ["curl.exe", "-fLsS", "--connect-timeout", "10", "--max-time", "25", url],
        check=True, capture_output=True,
    )
    return result.stdout


def now():
    return datetime.now(TAIPEI).isoformat(timespec="seconds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default=datetime.now(TAIPEI).strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--delay", type=float, default=2)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}", args.snapshot) or not 2 <= args.delay < float("inf"):
        parser.error("Use snapshot YYYYMMDD-HHMMSS and delay of at least two seconds")
    folder = ROOT / "data" / "raw" / args.snapshot
    folder.mkdir(parents=True, exist_ok=False)
    payload = download(OCCUPATIONS)
    occupations = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    names = {row["通俗代碼"]: row["標準職務名稱"] for row in occupations}
    if set(CODES) - names.keys():
        raise ValueError("Configured codes missing from official taxonomy")
    (folder / "occupations.csv").write_bytes(payload)
    (folder / "occupations_source.json").write_text(
        json.dumps({"url": OCCUPATIONS, "fetched_at": now(), "rows": len(occupations)}), encoding="utf-8"
    )
    with (folder / "requests.jsonl").open("w", encoding="utf-8") as manifest:
        for city, districts in DISTRICTS.items():
            for zip_code, district in districts.items():
                for code in CODES:
                    url = f"{JOBS}?" + urlencode(dict(city=city, zipno=zip_code, jobno=code, count=LIMIT))
                    entry = dict(url=url, city=city, zipno=zip_code, district=district, jobno=code,
                                 official_name=names[code], count=LIMIT, requested_at=now())
                    payload = None
                    for attempt in (1, 2):
                        time.sleep(args.delay if attempt == 1 else max(args.delay, 10))
                        try:
                            payload = download(url)
                            break
                        except subprocess.CalledProcessError as error:
                            entry["error"] = error.stderr.decode("utf-8", errors="replace").strip()
                            # Stop retrying on forbidden or rate-limited responses.
                            if re.search(r"\b(?:403|429)\b", entry["error"]):
                                break
                    entry.update(attempts=attempt, finished_at=now())
                    if payload is not None:
                        entry.pop("error", None)
                        filename = f"{city}_{zip_code}_{code}.xml"
                        (folder / filename).write_bytes(payload)
                        entry["file"] = filename
                        try:
                            entry["rows"] = len(parse_jobs(payload))
                            entry["status"] = "ok"
                        except (ET.ParseError, UnicodeError, ValueError) as error:
                            entry.update(status="invalid_response", error=str(error))
                    else:
                        entry["status"] = "request_failed"
                    manifest.write(json.dumps(entry, ensure_ascii=False) + "\n")
                    manifest.flush()
                    if entry["status"] == "request_failed" and re.search(r"\b(?:403|429)\b", entry["error"]):
                        raise SystemExit("Stopped on HTTP access or rate limit response")
    print(folder)


if __name__ == "__main__":
    main()
