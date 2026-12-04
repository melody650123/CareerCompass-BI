"""Validate a collected snapshot and export analysis-ready vacancy records."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import json
import re
from urllib.parse import parse_qs, urlsplit

from collect import CODES, DISTRICTS, ROOT, parse_jobs

FIELDS = """OCCU_DESC WK_TYPE CJOB1_COUNT CJOB_NAME1 CJOB2_COUNT CJOB_NAME2
JOB_PERSON STOP_DATE JOB_DETAIL CITYNAME EXPERIENCE WKTIME SALARYCD NT_L NT_U
EDGRDESC URL_QUERY COMPNAME TRANDATE""".split()
ROLE_PATTERNS = {
    "前端工程師": r"前端|front[\s-]?end",
    "後端工程師": r"後端|back[\s-]?end",
    "UI/UX 設計師": r"(?<![a-z])(?:ui|ux)(?![a-z])|介面設計|使用者體驗設計",
    "資料分析師": r"(?:資料|數據|大數據|商業數據)分析|data analy(?:st|tics)",
    "AI 工程師": r"(?<![a-z])(?:ai|mlops|llm)(?![a-z])|人工智慧|機器學習|machine learning|深度學習",
    "系統分析師": r"系統分析師|系統分析工程師|systems? analyst",
    "行動 App 工程師": r"(?<![a-z])(?:app|ios|android|flutter)(?![a-z])|行動應用|mobile (?:app|developer|engineer)",
}


def job_key(row):
    url = row.get("URL_QUERY", "").strip()
    parts = urlsplit(url)
    params = {key.upper(): values[0] for key, values in parse_qs(parts.query).items()}
    if parts.hostname == "job.taiwanjobs.gov.tw" and params.get("HIRE_ID"):
        return ("hire", params.get("EMPLOYER_ID", ""), params["HIRE_ID"])
    if parts.scheme in ("http", "https") and parts.netloc:
        return ("url", url)
    return ("row", tuple(sorted(row.items())))


def classify(row):
    title = row.get("OCCU_DESC", "")
    return [role for role, pattern in ROLE_PATTERNS.items() if re.search(pattern, title, re.I)]


def missing(value):
    return value.strip() in ("", "-", "--", "－")


def invalid_date(value):
    if missing(value):
        return False
    try:
        if not re.fullmatch(r"[0-9]{8}", value):
            return True
        datetime.strptime(value, "%Y%m%d")
        return False
    except ValueError:
        return True


def salary_number(value):
    text = value.strip().replace(",", "")
    return int(text) if text.isascii() and text.isdecimal() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}", args.snapshot):
        parser.error("Use snapshot YYYYMMDD-HHMMSS")
    source = ROOT / "data" / "raw" / args.snapshot
    destination = ROOT / "data" / "processed" / args.snapshot
    requests = [json.loads(line) for line in (source / "requests.jsonl").read_text(encoding="utf-8").splitlines()]
    expected = {(city, zip_code, code) for city, districts in DISTRICTS.items()
                for zip_code in districts for code in CODES}
    actual = {(entry["city"], entry["zipno"], entry["jobno"]) for entry in requests}
    if actual - expected or len(requests) != len(actual):
        raise ValueError("Request manifest contains unplanned or duplicate batches")
    with (source / "occupations.csv").open(encoding="utf-8-sig", newline="") as file:
        occupation_rows = list(csv.DictReader(file))
    taxonomy = Counter(row["通俗代碼"].strip() for row in occupation_rows)

    selected = {}
    extra_fields = set()
    per_city = Counter()
    per_code = Counter()
    quality = Counter()
    for entry in requests:
        if entry["status"] != "ok":
            continue
        batch = parse_jobs((source / entry["file"]).read_bytes())
        if entry["rows"] != len(batch):
            raise ValueError(f"Row count mismatch in {entry['file']}")
        per_city[entry["city"]] += len(batch)
        per_code[entry["jobno"]] += len(batch)
        for row in batch:
            extra_fields.update(row.keys() - set(FIELDS))
            if row["CJOB2_COUNT"].strip() != entry["jobno"]:
                quality["query_code_mismatches"] += 1
            district = entry["district"].replace("台", "臺")
            if not row["CITYNAME"].replace("台", "臺").startswith(district):
                quality["query_location_mismatches"] += 1
            key = job_key(row)
            if key in selected:
                if row != selected[key][0]:
                    quality["duplicate_rows_with_conflicting_values"] += 1
                if row.get("TRANDATE", "") <= selected[key][0].get("TRANDATE", ""):
                    continue
            selected[key] = (row, entry)
    unique_by_city = Counter()
    targets_by_city = Counter()
    roles = Counter(dict.fromkeys(ROLE_PATTERNS, 0))
    blanks = Counter()
    output = []
    for row, entry in selected.values():
        unique_by_city[entry["city"]] += 1
        tags = classify(row)
        roles.update(tags)
        targets_by_city[entry["city"]] += bool(tags)
        for field in FIELDS:
            blanks[field] += missing(row.get(field, ""))
        stop_date = row.get("STOP_DATE", "")
        open_until_filled = stop_date.strip() == "額滿為止"
        quality["stop_date_until_filled"] += open_until_filled
        quality["invalid_STOP_DATE"] += not open_until_filled and invalid_date(stop_date)
        quality["invalid_TRANDATE"] += invalid_date(row.get("TRANDATE", ""))
        lower, upper = (salary_number(row.get(field, "")) for field in ("NT_L", "NT_U"))
        quality["salary_both_numeric"] += lower is not None and upper is not None
        quality["salary_reversed"] += lower is not None and upper is not None and lower > upper
        quality["without_hire_id"] += job_key(row)[0] != "hire"
        quality["occupation_code_missing_from_taxonomy"] += row["CJOB2_COUNT"].strip() not in taxonomy
        output.append(dict(row, source_file=entry["file"], query_city=entry["city"],
                           query_zipno=entry["zipno"], query_district=entry["district"],
                           query_jobno=entry["jobno"], target_roles="|".join(tags)))

    destination.mkdir(parents=True, exist_ok=True)
    fields = FIELDS + sorted(extra_fields) + [
        "source_file", "query_city", "query_zipno", "query_district", "query_jobno", "target_roles"
    ]
    for filename, rows in (("vacancies.csv", output),
                           ("target_vacancies.csv", [row for row in output if row["target_roles"]])):
        with (destination / filename).open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    report = {
        "snapshot": args.snapshot,
        "started_at": requests[0]["requested_at"] if requests else None,
        "finished_at": requests[-1]["finished_at"] if requests else None,
        "requests_expected": len(expected),
        "requests_logged": len(requests),
        "requests_by_status": dict(Counter(entry["status"] for entry in requests)),
        "requests_zero_rows": sum(entry.get("rows") == 0 for entry in requests),
        "requests_at_limit": sum(entry.get("rows", 0) >= entry["count"] for entry in requests),
        "occupation_rows": len(occupation_rows),
        "occupation_blank_codes": taxonomy[""],
        "occupation_duplicate_code_rows": sum(count - 1 for code, count in taxonomy.items() if code),
        "raw_job_rows": sum(per_city.values()),
        "unique_job_rows": len(output),
        "duplicate_job_rows": sum(per_city.values()) - len(output),
        "target_job_rows": sum(bool(row["target_roles"]) for row in output),
        "raw_rows_by_city": dict(per_city),
        "unique_rows_by_city": dict(unique_by_city),
        "target_rows_by_city": dict(targets_by_city),
        "raw_rows_by_jobno": dict(per_code),
        "unique_rows_by_target_role": dict(roles),
        "missing_values_by_field": dict(blanks),
        "quality_checks": dict(quality),
    }
    result = json.dumps(report, ensure_ascii=False, indent=2)
    (destination / "quality.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
