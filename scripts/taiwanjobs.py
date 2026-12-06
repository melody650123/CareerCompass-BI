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
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TAIPEI = timezone(timedelta(hours=8))
JOBS = "https://free.taiwanjobs.gov.tw/webservice_taipei/Webservice.ashx"
OCCUPATIONS = "https://apiservice.mol.gov.tw/OdService/download/A17020000J-000035-Ej4"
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


def job_key(row):
    url = row.get("URL_QUERY", "").strip()
    parts = urlsplit(url)
    params = {key.upper(): values[0] for key, values in parse_qs(parts.query).items()}
    if parts.hostname == "job.taiwanjobs.gov.tw" and params.get("HIRE_ID"):
        return ("hire", params.get("EMPLOYER_ID", ""), params["HIRE_ID"])
    if parts.scheme in ("http", "https") and parts.netloc:
        return ("url", url)
    return ("row", tuple(sorted(row.items())))


