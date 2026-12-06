"""Collect TaiwanJobs by explicit county and official occupation code or prefix."""
import argparse
import csv
import io
import json
import re
import subprocess
import time
from urllib.parse import urlencode
from xml.etree.ElementTree import ParseError

from taiwanjobs import JOBS, LIMIT, OCCUPATIONS, ROOT, download, now, parse_jobs

CITIES = "01 31 11 33 12 34 35 13 38 37 39 14 40 15 02 43 32 45 46 44 23 24".split()
ADJACENT = {"040302", "140305", "210105"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default=now()[:19].replace("-", "").replace(":", "").replace("T", "-"))
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}", args.snapshot):
        parser.error("Use snapshot YYYYMMDD-HHMMSS")
    folder = ROOT / "data" / "raw" / args.snapshot
    folder.mkdir(parents=True, exist_ok=False)
    payload = download(OCCUPATIONS)
    (folder / "occupations.csv").write_bytes(payload)
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    names = {row["通俗代碼"].strip(): row["標準職務名稱"].strip() for row in rows}
    if not ADJACENT | {"0800", "0503"} <= names.keys():
        raise ValueError("Configured adjacent occupations missing from taxonomy")
    names["08"] = names["0800"]
    codes = ["08", "0503", *sorted(ADJACENT)]
    (folder / "occupations_source.json").write_text(json.dumps(
        dict(url=OCCUPATIONS, fetched_at=now(), rows=len(rows), codes=codes, cities=CITIES), indent=2), encoding="utf-8")

    with (folder / "requests.jsonl").open("w", encoding="utf-8") as manifest:
        def fetch(code, city=""):
            params = dict(jobno=code, count=LIMIT)
            if city:
                params["city"] = city
            url = JOBS + "?" + urlencode(params)
            entry = dict(url=url, jobno=code, official_name=names[code], city=city,
                         zipno="", count=LIMIT, requested_at=now())
            response = None
            stop = False
            for attempt in (1, 2):
                time.sleep(2 if attempt == 1 else 10)
                try:
                    response = download(url)
                    break
                except subprocess.CalledProcessError as exc:
                    entry["error"] = exc.stderr.decode("utf-8", errors="replace").strip()
                    stop = bool(re.search(r"\b(?:403|429)\b", entry["error"]))
                    if stop:
                        break
            entry.update(finished_at=now(), attempts=attempt)
            count = None
            if response is None:
                entry["status"] = "request_failed"
            else:
                entry.pop("error", None)
                filename = f"{city or 'all'}_{code}.xml"
                (folder / filename).write_bytes(response)
                entry["file"] = filename
                try:
                    count = len(parse_jobs(response))
                    entry.update(rows=count, status="ok")
                except (ValueError, UnicodeError, ParseError) as exc:
                    entry.update(status="invalid_response", error=str(exc))
            manifest.write(json.dumps(entry, ensure_ascii=False) + "\n")
            manifest.flush()
            if stop:
                raise SystemExit("Stopped on HTTP access or rate-limit response")
            return count

        for code in codes:
            for city in CITIES:
                if fetch(code, city) == LIMIT and code in {"08", "0503"}:
                    for child in sorted(names):
                        if len(child) == 6 and child.startswith(code):
                            fetch(child, city)
    print(folder)


if __name__ == "__main__":
    main()
