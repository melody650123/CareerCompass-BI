"""Clean one local TaiwanJobs snapshot and export Power BI CSV tables."""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal
import csv
import hashlib
import json
import re
import unicodedata

from collect import ROOT, parse_jobs
from check_quality import FIELDS, job_key

# Role, explicit title, corroborating duties, eligible official occupation codes.
WEB = {"050313", "080202", "080203", "080301", "080304"}
RULES = [
    ("前端工程師", r"前端|front[ -]?end|網頁切版",
     r"網頁切版|頁面切版|使用.{0,12}前端技術進行網頁程式開發", WEB),
    ("後端工程師", r"後端|back[ -]?end",
     r"實作後端服務|開發.{0,6}後端系統|後台軟體程式碼|框架撰寫\s*restful api", WEB),
    ("UI/UX 設計師", r"(?:ui\s*/?\s*ux|ui|ux).{0,5}(?:設計|designer)|介面設計師|使用者體驗設計",
     r"(?:設計|製作).{0,8}(?:使用者介面|互動原型)|使用者研究.{0,25}原型", WEB | {"080190"}),
    ("資料分析師", r"(?:資料|數據|大數據)分析(?:師|工程師)|data analyst",
     r"(?:製作|建立).{0,15}(?:數據儀表板|分析報表).{0,35}(?:洞察|決策)", WEB | {"080190"}),
    ("AI 工程師", r"ai\s*(?:工程師|系統設計師|提示工程師)|prompt engineer|機器學習工程師|大型語言模型資料工程師|llm data engineer",
     r"ai\s*model\s*(?:conversion|training)|(?:開發|訓練).{0,8}(?:生成式\s*ai|機器學習模型|大型語言模型)", {"080190", "080202", "080203", "080305"}),
    ("系統分析師", r"系統分析(?:師|工程師)|systems? analyst",
     r"系統需求訪談.{0,35}系統流程規劃|需求訪談.{0,25}流程評估", {"080301", "080302"}),
    ("行動 App 工程師", r"(?:行動\s*(?:app|應用)|android|ios|flutter|mobile app)\s*(?:開發|工程師|developer|engineer)|app\s*(?:開發工程師|工程師|developer)",
     r"(?:開發|維護).{0,8}(?:原生|行動)\s*(?:app|應用程式)", WEB),
]
OTHER = r"講師|專案管理|專案經理|維修|韌體|firmware|資安|故障分析|設備|自動化|測試工程師|機房|維護工程師|\bqa\b|網管|網路管理|erp|etl|camera|fpga|plc|scada"
SKILLS = {
    "python": ("Python", "Python3", "Python 3"),
    "java": ("Java", "Java SE", "Java EE", "J2EE"),
    "kotlin": ("Kotlin",),
    "sql": ("SQL", "T-SQL", "PL/SQL", "PLSQL", "SQL 語法", "結構化查詢語言"),
    "power_bi": ("Power BI", "PowerBI", "Microsoft Power BI"),
    "figma": ("Figma",),
    "react": ("React", "React.js", "ReactJS"),
    "react_native": ("React Native",),
    "aws": ("AWS", "Amazon Web Services", "亞馬遜雲端服務"),
    "gcp": ("GCP", "Google Cloud", "Google Cloud Platform"),
    "azure": ("Azure", "Microsoft Azure"),
    "javascript": ("JavaScript", "Java Script", "ECMAScript"),
    "typescript": ("TypeScript", "Type Script"),
    "html": ("HTML", "HTML5"), "css": ("CSS", "CSS3"),
    "angular": ("Angular", "AngularJS"), "vue": ("Vue", "Vue.js", "VueJS"),
    "nodejs": ("Node.js", "NodeJS", "Node JS"),
    "php": ("PHP",), "laravel": ("Laravel",),
    "csharp": ("C#", "C Sharp", "CSharp"), "cpp": ("C++", "VC++", "Visual C++"),
    "dotnet": (".NET", ".NET Core", "ASP.NET", "ASP.Net Core", "VB.NET", "dotnet"),
    "spring": ("Spring Framework", "Spring MVC", "Spring"),
    "spring_boot": ("Spring Boot", "SpringBoot"),
    "rest_api": ("REST API", "RESTful API", "RESTful APIs"),
    "api": ("API", "APIs", "WebAPI", "Web API"),
    "git": ("Git",), "github": ("GitHub",), "gitlab": ("GitLab",),
    "docker": ("Docker",), "kubernetes": ("Kubernetes", "K8s"),
    "linux": ("Linux",), "android": ("Android",), "ios": ("iOS",),
    "swift": ("Swift",), "flutter": ("Flutter",),
    "mysql": ("MySQL",), "postgresql": ("PostgreSQL", "Postgres"),
    "sql_server": ("SQL Server", "MSSQL", "MS SQL Server"),
    "mongodb": ("MongoDB", "Mongo DB"), "redis": ("Redis",),
    "opensearch": ("OpenSearch",), "oracle_db": ("Oracle Database", "Oracle DB"),
    "pandas": ("pandas",), "numpy": ("NumPy",), "excel": ("Excel", "Microsoft Excel", "MS Excel"),
    "selenium": ("Selenium",), "playwright": ("Playwright",),
    "ci_cd": ("CI/CD", "CI / CD"),
    "llm": ("LLM", "LLMs", "Large Language Model", "大型語言模型", "大語言模型"),
    "rag": ("RAG", "Retrieval-Augmented Generation", "檢索增強生成"),
    "machine_learning": ("Machine Learning", "機器學習"),
    "deep_learning": ("Deep Learning", "深度學習"),
    "nlp": ("NLP", "Natural Language Processing", "自然語言處理"),
    "pytorch": ("PyTorch",), "tensorflow": ("TensorFlow",),
    "etl": ("ETL",), "powerbuilder": ("PowerBuilder",),
    "fpga": ("FPGA",), "plc": ("PLC",), "scada": ("SCADA",),
    "rwd": ("RWD", "響應式網頁設計", "Responsive Web Design"),
}
MISSING = {"", "-", "--", "—", "–", "n/a", "null", "未提供", "未填寫"}


def normalized(value):
    return unicodedata.normalize("NFKC", value or "").strip()


def cleaned(value):
    text = normalized(value)
    return None if text.casefold() in MISSING else text


def date(value):
    text = cleaned(value)
    if text and re.fullmatch(r"[0-9]{8}", text):
        try:
            return datetime.strptime(text, "%Y%m%d").date().isoformat()
        except ValueError:
            pass
    return None


def positive_number(value):
    text = cleaned(value)
    if text and re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", text):
        amount = Decimal(text.replace(",", ""))
        if amount > 0:
            return amount
    return None


def salary(row):
    method = cleaned(row.get("SALARYCD")) or ""
    units = [unit for unit, pattern in (
        ("月薪", r"月薪|按月"), ("時薪", r"時薪|按時|每小時"), ("年薪", r"年薪|按年"),
        ("日薪", r"日薪|按日"), ("週薪", r"週薪|周薪|按週"), ("論件", r"論件|按件|每件"),
    ) if re.search(pattern, method)]
    by_qualification = bool(re.search(r"依.{0,12}(?:學經歷|證照).{0,8}核薪", method))
    negotiated = bool(re.search(r"面議|議薪", method))
    unit = units[0] if len(units) == 1 else None
    scheme = "依學經歷或證照核薪" if by_qualification else (
        "面議" if negotiated else ("定期或計件" if unit else ("其他" if method else None))
    )
    low, high = (positive_number(row.get(field)) for field in ("NT_L", "NT_U"))
    issues = [field + "_格式錯誤" for field, amount in (("NT_L", low), ("NT_U", high))
              if cleaned(row.get(field)) is not None and amount is None]
    if low is not None and high is not None and low > high:
        issues.append("上下限倒置")
        low = high = None
    midpoint = (low + high) / 2 if low is not None and high is not None and unit else None
    return dict(salary_type="面議" if negotiated else ("依條件核薪" if by_qualification else unit or "待確認"),
                salary_unit=unit, pay_method=scheme, salary_terms=row.get("SALARYCD") if method else None,
                salary_min=low, salary_max=high,
                salary_midpoint_estimate=midpoint, salary_issue="|".join(issues) or None)


def skill_matcher():
    aliases = {}
    for key, names in SKILLS.items():
        for name in names:
            alias = normalized(name).casefold()
            if alias in aliases and aliases[alias] != key:
                raise ValueError(f"Skill alias collision: {alias}")
            aliases[alias] = key
    tokens = sorted(aliases, key=len, reverse=True)
    alternatives = []
    for token in tokens:
        prefix = r"(?<![a-z0-9_])" if token[0].isascii() else ""
        suffix = r"(?![a-z0-9_])" if token[-1].isascii() else ""
        alternatives.append(prefix + re.escape(token) + suffix)
    return aliases, re.compile("|".join(alternatives))


def classify(title, detail, occupation_code):
    title = title or ""
    detail = detail or ""
    if re.search(r"全端|full[ -]?stack", title, re.I):
        return "待確認", "全端職稱，無單一主要職涯"
    title_hits = [(role, re.search(pattern, title, re.I)) for role, pattern, _, _ in RULES]
    matches = [(role, match.group()) for role, match in title_hits if match]
    if len(matches) == 1:
        role, evidence = matches[0]
        return role, "職稱：" + evidence
    if len(matches) > 1:
        return "待確認", "多重職稱：" + "、".join(role for role, _ in matches)
    if re.search(OTHER, title, re.I):
        return "其他", "職稱屬其他職務"
    matches = []
    for role, _, pattern, codes in RULES:
        evidence = re.search(pattern, detail, re.I)
        if occupation_code in codes and evidence:
            matches.append((role, evidence.group()))
    if len(matches) == 1:
        role, evidence = matches[0]
        return role, f"官方職類 {occupation_code} ＋ 工作內容：{evidence}"
    if matches:
        return "待確認", "多種工作內容：" + "、".join(role for role, _ in matches)
    return "待確認", "職稱與工作內容證據不足"


def clean_row(row, entry, row_number, vacancy_id, taxonomy):
    fields = {field: cleaned(row.get(field)) for field in row}
    title, detail = fields["OCCU_DESC"], fields.get("JOB_DETAIL")
    code = fields["CJOB2_COUNT"]
    role, evidence = classify(title, detail, code if code in taxonomy else None)
    location = (fields["CITYNAME"] or "").replace("台", "臺")
    match = re.fullmatch(r"(臺北市|新北市|桃園市|新竹市|新竹縣)\s*(.*)", location)
    city, district = match.groups() if match else (None, None)
    if district == city or not re.fullmatch(r"[\u4e00-\u9fff]+[區鄉鎮市]", district or ""):
        district = None
    education = fields.get("EDGRDESC")
    education = {"不限": "不拘", "學歷不拘": "不拘", "專科學校": "專科",
                 "大學本科": "大學", "研究所碩士": "碩士", "高中職": "高中／高職"}.get(education, education)
    exp = fields.get("EXPERIENCE")
    match = re.fullmatch(r"([0-9]+)\s*(年|個月|月)\s*(?:以上)?", exp or "")
    min_months = None
    if exp in {"無", "不拘", "無經驗可", "經驗不拘"}:
        experience = "無最低經驗要求"
        min_months = 0
    elif match:
        years_or_months, unit = match.groups()
        min_months = int(years_or_months) * (12 if unit == "年" else 1)
        experience = "有最低經驗要求"
    else:
        experience = "待確認" if exp else None
    stop = fields.get("STOP_DATE")
    return dict(
        vacancy_id=vacancy_id, source_file=entry["file"], source_row=row_number,
        source_job_url=fields["URL_QUERY"], title=title, company=fields.get("COMPNAME"),
        occupation_code=code, occupation_name=taxonomy.get(code),
        career=role, career_evidence=evidence, job_detail=detail, city=city, district=district,
        query_zipno=entry["zipno"], work_type=fields.get("WK_TYPE"), work_time=fields.get("WKTIME"),
        education=education, experience=experience, experience_min_months=min_months,
        openings=positive_number(fields.get("JOB_PERSON")), updated_date=date(fields.get("TRANDATE")),
        deadline_date=date(stop), deadline_status="額滿為止" if stop == "額滿為止" else (
            "指定日期" if date(stop) else ("格式待確認" if stop else "未提供")
        ),
        **salary(row),
    )


def read_snapshot(source):
    with (source / "occupations.csv").open(encoding="utf-8-sig", newline="") as file:
        taxonomy = {row["通俗代碼"].strip(): row["標準職務名稱"].strip() for row in csv.DictReader(file)}
    requests = [json.loads(line) for line in (source / "requests.jsonl").read_text(encoding="utf-8").splitlines()]
    files = [entry["file"] for entry in requests if entry["status"] == "ok"]
    if len(set(files)) != len(files) or set(files) != {path.name for path in source.glob("*.xml")}:
        raise ValueError("Manifest and raw XML files do not agree")
    rows = []
    for entry in requests:
        if entry["status"] != "ok":
            raise ValueError(f"Incomplete snapshot: {entry}")
        batch = parse_jobs((source / entry["file"]).read_bytes())
        if len(batch) != entry["rows"]:
            raise ValueError(f"Row count mismatch in {entry['file']}")
        rows.extend((row, entry, index) for index, row in enumerate(batch, 1))
    return taxonomy, rows


def stable_key(row):
    try:
        return job_key(row)
    except ValueError:
        return ("row", tuple(sorted(row.items())))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}", args.snapshot):
        parser.error("Use snapshot YYYYMMDD-HHMMSS")
    source = ROOT / "data" / "raw" / args.snapshot
    taxonomy, originals = read_snapshot(source)
    winners = {}
    for row, entry, index in originals:
        key = stable_key(row)
        previous = winners.get(key)
        if previous is None or (date(row.get("TRANDATE")) or "") > (date(previous[0].get("TRANDATE")) or ""):
            winners[key] = (row, entry, index)
    aliases, matcher = skill_matcher()
    vacancies, links = [], []
    for key, (row, entry, index) in winners.items():
        if key[0] == "hire":
            vacancy_id = f"twjobs-{key[1]}-{key[2]}"
        else:
            vacancy_id = "twjobs-" + hashlib.sha256(repr(key).encode("utf-8")).hexdigest()
        job = clean_row(row, entry, index, vacancy_id, taxonomy)
        # Unicode/case normalization for matching only. Keep evidence traceable to the source row.
        detail = normalized(row.get("JOB_DETAIL"))
        seen = set()
        for match in matcher.finditer(detail.casefold()):
            alias = match.group()
            skill = aliases[alias]
            if skill not in seen:
                links.append(dict(vacancy_id=vacancy_id, skill_id=skill, matched_alias=alias))
                seen.add(skill)
        job["skill_count"] = len(seen)
        vacancies.append(job)
    if not vacancies:
        raise ValueError("There are no job rows to clean")
    dictionary = [dict(skill_id=key, skill_name=names[0], aliases="|".join(names))
                  for key, names in SKILLS.items()]
    ids = {r["vacancy_id"] for r in vacancies}
    pairs = {(r["vacancy_id"], r["skill_id"]) for r in links}
    if len(ids) != len(vacancies) or len(pairs) != len(links) or any(
        vacancy not in ids or skill not in SKILLS for vacancy, skill in pairs
    ):
        raise ValueError("Invalid primary or foreign keys")
    destination = ROOT / "data" / "processed" / args.snapshot
    destination.mkdir(parents=True, exist_ok=True)
    write_csv(destination / "vacancies_clean.csv", list(vacancies[0]), vacancies)
    write_csv(destination / "skill_dictionary.csv", ["skill_id", "skill_name", "aliases"], dictionary)
    write_csv(destination / "vacancy_skills.csv", ["vacancy_id", "skill_id", "matched_alias"], links)
    counts = Counter(dict.fromkeys([rule[0] for rule in RULES] + ["其他", "待確認"], 0))
    counts.update(r["career"] for r in vacancies)
    summary = {
        "snapshot": args.snapshot, "raw_rows": len(originals),
        "duplicate_rows_removed": len(originals) - len(vacancies), "clean_rows": len(vacancies),
        "raw_missing": {field: sum(cleaned(row.get(field)) is None for row, _, _ in originals)
                        for field in FIELDS},
        "clean_missing": {field: sum(row[field] is None for row in vacancies)
                          for field in vacancies[0]},
        "careers": dict(counts),
        "salary_types": dict(Counter(row["salary_type"] for row in vacancies)),
        "salary_issues": sum(bool(row["salary_issue"]) for row in vacancies),
        "deadline_status": dict(Counter(row["deadline_status"] for row in vacancies)),
        "dictionary_skills": len(dictionary), "observed_skills": len({row["skill_id"] for row in links}),
        "jobs_with_skills": sum(row["skill_count"] > 0 for row in vacancies), "skill_links": len(links),
        "skill_counts": dict(Counter(row["skill_id"] for row in links).most_common()),
    }
    (destination / "cleaning_quality.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
