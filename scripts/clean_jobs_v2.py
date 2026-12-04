"""Classify a nationwide snapshot and reconcile it with the V1 cohort."""
import argparse
from collections import Counter
import csv
from itertools import product
import hashlib
import json
import re

import clean_jobs as v1
from collect_v2 import CITIES

BASELINE = "20261204-000000"
COUNTIES = """臺北市 新北市 基隆市 桃園市 新竹市 新竹縣 苗栗縣 臺中市 南投縣 彰化縣 雲林縣
嘉義市 嘉義縣 臺南市 高雄市 屏東縣 宜蘭縣 花蓮縣 臺東縣 澎湖縣 金門縣 連江縣""".split()
REGION = re.compile("^(" + "|".join(COUNTIES) + r")\s*(.*)$")
TITLE_ALIASES = {
    "前端工程師": ("前端網頁開發｜網頁切版｜Frontend Developer｜Front-end Engineer",
                r"前端|網頁切版|front[ -]?end"),
    "後端工程師": ("後端開發｜伺服器端開發｜Backend Developer｜Server-side Engineer",
                r"後端|伺服器端開發|back[ -]?end|server[ -]side (?:developer|engineer)"),
    "UI/UX 設計師": ("使用者介面設計師｜互動設計師｜UX Designer｜UI Designer｜UX Researcher",
                   r"(?:\b(?:ui|ux)(?:\s*[/&]\s*(?:ui|ux))?|uiux)\s*(?:設計|designer|researcher)|(?:使用者介面|使用者體驗|互動)設計師"),
    "資料分析師": ("數據分析師｜商業智慧分析師｜Data Analyst｜BI Analyst｜Analytics Analyst",
                r"(?:資料|數據|商業智慧)分析(?:師|工程師)|\b(?:data|bi|analytics) analyst\b"),
    "AI 工程師": ("人工智慧工程師｜機器學習工程師｜AI 系統設計師｜ML Engineer｜Prompt Engineer｜LLM Data Engineer",
                r"(?:人工智慧|機器學習|深度學習|生成式\s*ai|ai\s*(?:系統|提示)?|大型語言模型資料)(?:工程師|設計師)|\b(?:ai|ml|machine learning|deep learning|prompt|mlops) engineer\b|\bllm data engineer\b"),
    "系統分析師": ("系統分析工程師｜資訊系統分析師｜System Analyst｜Systems Analyst",
                r"系統分析(?:師|工程師)|\bsystems? analyst\b"),
    "行動 App 工程師": ("行動應用開發｜Android Developer｜iOS Engineer｜Flutter Developer｜Mobile Developer",
                    r"(?:行動\s*(?:app|應用(?:程式)?)|app|android|ios|flutter|react native|mobile(?: app)?)\s*(?:開發|工程師|developer|engineer)"),
}
OTHER_GROUPS = [
    ("全端與一般軟體開發", r"全端|full[ -]?stack"),
    ("軟體專案與產品", r"專案管理|專案經理|project manager|產品經理|product manager"),
    ("資料工程與資料庫", r"資料(?:庫|工程師)|數據工程師|\betl\b|data engineer|\bdba\b"),
    ("測試與品質工程", r"測試工程|\bqa\b|quality assurance"),
    ("資安、網路與維運", r"資安|網管|網路管理|系統管理|機房|維護工程|security engineer"),
    ("韌體、嵌入式與工業資訊", r"韌體|firmware|嵌入式|自動化|\bcim\b|\bmes\b|\bplc\b|\bfpga\b|\bscada\b|\biot\b"),
    ("企業系統與資訊支援", r"\b(?:erp|mis|pos)\b|系統支援|資訊助理|資訊設備|技術支援"),
]
NON_IT = re.compile(r"^(?:作業員|包裝員|清潔員|保全員|會計人員|門市銷售|行政助理|行政人員|業務助理|業務員|護理師|行政工讀)|磊晶/設備|故障分析工程師")
ADJACENT_EVIDENCE = re.compile(
    r"\b(?:figma|power\s*bi|tableau|sql|ux research|ui design)\b|網頁切版|使用者研究|介面原型|儀表板|資料視覺化|網頁設計師", re.I)

EXTRA_SKILLS = {
    "go": ("Golang", "Go 語言", "Go language"), "rust": ("Rust",),
    "ruby": ("Ruby",), "scala": ("Scala",), "perl": ("Perl",),
    "objective_c": ("Objective-C", "Objective C"), "bash": ("Bash",),
    "django": ("Django",), "flask": ("Flask",), "fastapi": ("FastAPI", "Fast API"),
    "express": ("Express.js", "ExpressJS"), "nextjs": ("Next.js", "NextJS"),
    "nestjs": ("NestJS", "Nest.js"), "nuxt": ("Nuxt", "Nuxt.js"),
    "tailwind": ("Tailwind CSS", "TailwindCSS"), "jquery": ("jQuery",),
    "sqlite": ("SQLite",), "mariadb": ("MariaDB",), "elasticsearch": ("Elasticsearch",),
    "snowflake": ("Snowflake",), "bigquery": ("BigQuery", "Big Query"),
    "spark": ("Apache Spark", "PySpark"), "airflow": ("Apache Airflow", "Airflow"),
    "kafka": ("Kafka", "Apache Kafka"), "terraform": ("Terraform",),
    "jenkins": ("Jenkins",), "github_actions": ("GitHub Actions",),
    "gke": ("GKE", "Google Kubernetes Engine"), "aws_ec2": ("Amazon EC2", "AWS EC2", "EC2"),
    "aws_s3": ("Amazon S3", "AWS S3"), "aws_lambda": ("AWS Lambda",),
    "tableau": ("Tableau",), "looker_studio": ("Looker Studio", "Google Data Studio"),
    "spss": ("SPSS",), "sas": ("SAS",), "data_viz": ("資料視覺化", "數據視覺化", "data visualization"),
    "data_warehouse": ("Data Warehouse", "資料倉儲", "數據倉庫"),
    "scikit_learn": ("scikit-learn", "sklearn"), "opencv": ("OpenCV",),
    "langchain": ("LangChain",), "hugging_face": ("Hugging Face", "HuggingFace"),
    "prompt_engineering": ("Prompt Engineering", "提示工程", "提示詞工程"),
    "mlops": ("MLOps", "ML Ops"), "computer_vision": ("Computer Vision", "電腦視覺", "計算機視覺"),
    "adobe_xd": ("Adobe XD",), "sketch_app": ("Sketch App", "Sketch 繪圖"),
    "user_research": ("User Research", "使用者研究", "用戶研究"),
    "usability_testing": ("Usability Testing", "可用性測試"),
    "wireframe": ("Wireframe", "Wireframes", "線框圖"),
    "agile": ("Agile", "敏捷開發", "敏捷式開發"), "scrum": ("Scrum",),
    "jira": ("Jira",), "confluence": ("Confluence",), "pmp": ("PMP",),
    "project_management": ("專案管理", "Project Management"),
}
REQUIRED = r"必須|必備|必需|必要條件|必備條件|硬性要求|\bmust(?: have)?\b|\brequired\b"
PREFERRED = r"加分|尤佳|優先考慮|優先錄取|為佳|更佳|\bpreferred\b|\bnice[- ]to[- ]have\b|\ba plus\b"
NOT_REQUIRED = r"非必須|非必要|非必備|不要求|不需|不必|\bnot required\b"
QUALIFICATION_HEADER = re.compile(
    r"^(?:必要(?:條件|技能)|必備(?:條件|技能)|加分(?:條件|技能|項目)?|"
    r"(?:required|preferred)(?: skills| qualifications)?|nice[- ]to[- ]have)$", re.I)
NEUTRAL_HEADER = re.compile(r"^(?:工作內容|職務說明|其他條件|工作技能|技能要求|基本條件|資格條件|responsibilities|qualifications)\s*[:：]?$", re.I)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def role_for(title, detail, code):
    if re.search(OTHER_GROUPS[0][1], title, re.I):
        return "其他", OTHER_GROUPS[0][0], "明確全端職稱"
    matches = [(label, re.search(pattern, title, re.I)) for label, (_, pattern) in TITLE_ALIASES.items()]
    hits = [(label, match.group()) for label, match in matches if match]
    if len(hits) > 1:
        return "待確認", "", "職稱含多種方向：" + "、".join(label for label, _ in hits)
    if hits and not re.search(r"講師|課程|軟體測試|\bqa\b|硬體測試", title, re.I):
        return hits[0][0], "", "職稱：" + hits[0][1]
    for group, pattern in OTHER_GROUPS[1:]:
        if re.search(pattern, title, re.I):
            return "其他", group, "相鄰職務職稱：" + group
    if NON_IT.search(title) or re.search(v1.OTHER, title, re.I):
        return "其他", "其他職務", "職稱指向其他職務"
    role, evidence = v1.classify(title, detail, code)
    return role, "", evidence


def requirement(text):
    if re.search(PREFERRED, text, re.I):
        return "加分"
    if re.search(NOT_REQUIRED, text, re.I):
        return "未標示"
    if re.search(REQUIRED, text, re.I):
        return "必要"
    return ""


def skill_links(vacancy_id, detail, aliases, matcher):
    per_skill = {}
    context = ""
    for line in (detail or "").splitlines():
        line = line.strip()
        if not line:
            context = ""
            continue
        header = re.sub(r"^[\s#【\[（(一二三四五六七八九十0-9、.)-]+|[】\]）):：\s]+$", "", line)
        if NEUTRAL_HEADER.fullmatch(header):
            context = ""
            continue
        label = requirement(header)
        if label and QUALIFICATION_HEADER.fullmatch(header):
            context = label
            continue
        prefix, separator, remainder = line.partition(":")
        inline = requirement(prefix) if separator and len(prefix) <= 18 else ""
        if inline:
            line = remainder
        for clause in re.split(r"[。；;!?]+|(?<=[a-z0-9)])\.\s+", line, flags=re.I):
            match_text = clause.casefold()
            alternatives = [group.span() for group in re.finditer(r"\([^()]*\)", match_text)
                            if re.search(r"\s/\s|或|\bor\b|擇一", group.group())
                            and len(list(matcher.finditer(group.group()))) > 1]
            for match in matcher.finditer(match_text):
                alias = match.group()
                skill = aliases[alias]
                # Commas may separate a skills list or change the qualification level.
                # Use the local phrase first, then an explicit heading.
                start = max(match_text.rfind(",", 0, match.start()), match_text.rfind("，", 0, match.start()))
                endings = [match_text.find(sep, match.end()) for sep in (",", "，")]
                stop = min((end for end in endings if end >= 0), default=len(match_text))
                local = match_text[start + 1:stop]
                local_label = requirement(local)
                whole_label = "" if re.search(REQUIRED, clause, re.I) and re.search(PREFERRED, clause, re.I) else requirement(clause)
                label = local_label or inline or whole_label or context or "未標示"
                if label == "必要" and (
                    any(start <= match.start() < stop for start, stop in alternatives)
                    or re.search(r"擇一|任選其一|\bone of\b", local, re.I)
                ):
                    label = "未標示"
                previous = per_skill.setdefault(skill, {})
                previous.setdefault(label, (alias, clause.strip()))
    for skill, evidence in per_skill.items():
        labels = set(evidence)
        label = "必要及加分皆有提及" if {"必要", "加分"} <= labels else (
            "必要" if "必要" in labels else "加分" if "加分" in labels else "未標示")
        chosen = [kind for kind in ("必要", "加分") if kind in labels] or ["未標示"]
        yield dict(vacancy_id=vacancy_id, skill_id=skill, requirement=label,
                   matched_alias=evidence[chosen[0]][0],
                   required_evidence=evidence.get("必要", ("", ""))[1],
                   preferred_evidence=evidence.get("加分", ("", ""))[1],
                   mention_evidence=evidence.get("未標示", ("", ""))[1])


def normalize_job(row, entry, index, key, taxonomy, baseline):
    job_id = f"twjobs-{key[1]}-{key[2]}" if key[0] == "hire" else (
        "twjobs-" + hashlib.sha256(repr(key).encode("utf-8")).hexdigest())
    job = v1.clean_row(row, entry, index, job_id, taxonomy)
    title, detail, code = job["title"] or "", job["job_detail"] or "", job["occupation_code"]
    prior = v1.classify(title, detail, code if code in taxonomy else None)
    role, subgroup, evidence = role_for(title, detail, code if code in taxonomy else None)
    raw_city = v1.normalized(row.get("CITYNAME"))
    match = REGION.fullmatch(raw_city.replace("台", "臺"))
    city, district = match.groups() if match else (None, "")
    if district == city or not re.fullmatch(r"[\u4e00-\u9fff]+[區鄉鎮市]", district):
        district = None
    # A code is broad; adjacent classes need positive digital evidence.
    target = role in TITLE_ALIASES
    digital = ADJACENT_EVIDENCE.search(title + "\n" + detail)
    if NON_IT.search(title) and not target:
        scope = "排除：職稱指向非資訊職務"
    elif target or (str(code).startswith("08") and code in taxonomy):
        scope = "納入：目標職涯或官方資訊職類"
    elif digital:
        scope = "納入：相鄰職類含數位工作證據"
    else:
        scope = "排除：相鄰職類缺少數位工作證據"
    if city is None:
        scope = "排除：工作地點無法確認為臺灣縣市"
    comparable = (job["salary_type"] in {"月薪", "時薪", "年薪", "日薪", "週薪", "論件"}
                  and job["salary_midpoint_estimate"] is not None)
    if not comparable:
        job["salary_midpoint_estimate"] = None
    job.update(original_career=baseline.get(job_id), v1_rule_career=prior[0], career=role,
               career_subgroup=subgroup, career_evidence=evidence, needs_review=int(role == "待確認"),
               city=city, district=district, raw_location=raw_city, query_city=entry["city"],
               query_occupation=entry["jobno"], scope_reason=scope,
               salary_comparable=int(comparable))
    return job


def summarize(jobs, links):
    roles = Counter(dict.fromkeys([*TITLE_ALIASES, "其他", "待確認"], 0))
    cities = Counter(dict.fromkeys(COUNTIES, 0))
    regions = {name: 0 for name in ("北部", "中部", "南部", "東部", "離島")}
    for index, city in enumerate(COUNTIES):
        region = "北部" if index < 6 else (
            "中部" if index < 11 else "南部" if index < 16 else "東部" if index < 19 else "離島")
        cities[city] += sum(row["city"] == city for row in jobs)
        regions[region] += cities[city]
    roles.update(row["career"] for row in jobs)
    valid = [r for r in jobs if r["salary_midpoint_estimate"] not in ("", None)]
    skill_jobs = sum(int(row["skill_count"]) > 0 for row in jobs)
    return dict(rows=len(jobs), careers=roles, counties=cities, regions=regions,
                target_rows=sum(roles[role] for role in TITLE_ALIASES),
                salary_samples=len(valid),
                salary_samples_by_unit=Counter(r["salary_unit"] for r in valid),
                monthly_salary_by_career=Counter(r["career"] for r in valid if r["salary_unit"] == "月薪"),
                salary_min_missing=sum(r["salary_min"] in ("", None) for r in jobs),
                salary_max_missing=sum(r["salary_max"] in ("", None) for r in jobs),
                jobs_with_skills=skill_jobs,
                skill_hit_rate=round(skill_jobs / len(jobs), 6) if jobs else None,
                skill_links=len(links), observed_skills=len({r["skill_id"] for r in links}),
                skill_requirements=Counter(r.get("requirement", "未標示") for r in links))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"\d{8}-\d{6}", args.snapshot) or args.snapshot == BASELINE:
        parser.error("Specify a second-stage snapshot (YYYYMMDD-HHMMSS)")
    source = v1.ROOT / "data/raw" / args.snapshot
    old = v1.ROOT / "data/processed" / BASELINE
    baseline_jobs = read_csv(old / "vacancies_clean.csv")
    baseline = {r["vacancy_id"]: r["career"] for r in baseline_jobs}
    manifest = [json.loads(line) for line in (source / "requests.jsonl").read_text(encoding="utf-8").splitlines()]
    config = json.loads((source / "occupations_source.json").read_text(encoding="utf-8"))
    expected = set(product(CITIES, config["codes"]))
    keys = [(request["city"], request["jobno"]) for request in manifest]
    if set(config["cities"]) != set(CITIES) or not expected <= set(keys) or len(keys) != len(set(keys)):
        raise ValueError("Incomplete or duplicate nationwide batch plan")
    taxonomy, originals = v1.read_snapshot(source)
    winners = {}
    for row, entry, index in originals:
        key = v1.stable_key(row)
        prior = winners.get(key)
        if prior is None or (v1.date(row.get("TRANDATE")) or "") > (v1.date(prior[0].get("TRANDATE")) or ""):
            winners[key] = (row, entry, index)
    jobs = [normalize_job(row, entry, index, key, taxonomy, baseline)
            for key, (row, entry, index) in winners.items()]
    accepted = [r for r in jobs if r["scope_reason"].startswith("納入")]
    excluded = [r for r in jobs if r["scope_reason"].startswith("排除")]
    if not accepted:
        raise ValueError("No relevant postings")
    taxonomy_v1, originals_v1 = v1.read_snapshot(v1.ROOT / "data/raw" / BASELINE)
    reviews = []
    for row, entry, index in originals_v1:
        reviewed = normalize_job(row, entry, index, v1.stable_key(row), taxonomy_v1, baseline)
        if reviewed["original_career"] in {"其他", "待確認"}:
            reviews.append({key: reviewed[key] for key in (
                "vacancy_id", "title", "source_file", "source_row", "source_job_url", "occupation_code",
                "original_career", "career", "career_subgroup", "career_evidence", "needs_review")})
    if len(reviews) != sum(career in {"其他", "待確認"} for career in baseline.values()):
        raise ValueError("Baseline review does not reconcile")
    dictionary = v1.SKILLS | EXTRA_SKILLS
    # Reuse the V1 tokenizer without changing the V1 program or any saved output.
    v1.SKILLS = dictionary
    aliases, matcher = v1.skill_matcher()
    links = []
    for job in accepted:
        matched = list(skill_links(job["vacancy_id"], job["job_detail"], aliases, matcher))
        job["skill_count"] = len(matched)
        links.extend(matched)
    if len({r["vacancy_id"] for r in jobs}) != len(jobs):
        raise ValueError("Duplicate vacancy identifiers")
    if len({(r["vacancy_id"], r["skill_id"]) for r in links}) != len(links):
        raise ValueError("Duplicate vacancy-skill pairs")
    destination = v1.ROOT / "data/processed" / args.snapshot
    destination.mkdir(parents=True, exist_ok=True)
    v1.write_csv(destination / "vacancies_clean.csv", list(accepted[0]), accepted)
    v1.write_csv(destination / "excluded_vacancies.csv", [field for field in accepted[0] if field != "skill_count"], excluded)
    v1.write_csv(destination / "vacancy_skills.csv",
                 ["vacancy_id", "skill_id", "requirement", "matched_alias", "required_evidence",
                  "preferred_evidence", "mention_evidence"], links)
    v1.write_csv(destination / "skill_dictionary.csv", ["skill_id", "skill_name", "aliases"],
                 [dict(skill_id=key, skill_name=names[0], aliases="|".join(names)) for key, names in dictionary.items()])
    v1.write_csv(destination / "career_dictionary.csv", ["career", "title_aliases", "title_pattern"],
                 [dict(career=role, title_aliases=names, title_pattern=pattern)
                  for role, (names, pattern) in TITLE_ALIASES.items()])
    v1.write_csv(destination / "v1_career_review.csv", list(reviews[0]), reviews)
    after = summarize(accepted, links)
    summary = dict(snapshot=args.snapshot, batches=len(manifest),
                   zero_batches=sum(r["rows"] == 0 for r in manifest),
                   capped_batches=sum(r["rows"] >= r["count"] for r in manifest),
                   query_code_mismatches=sum(not row["CJOB2_COUNT"].startswith(entry["jobno"])
                                             for row, entry, _ in originals),
                   query_city_mismatches=sum(not v1.normalized(row["CITYNAME"]).replace("台", "臺").startswith(
                       COUNTY_BY_CODE[entry["city"]]) for row, entry, _ in originals),
                   raw_rows=len(originals), duplicate_rows_removed=len(originals)-len(jobs),
                   excluded=len(excluded), exclusion_reasons=Counter(r["scope_reason"] for r in excluded),
                   shared_with_v1=sum(r["original_career"] is not None for r in accepted),
                   baseline_review=Counter(f'{r["original_career"]} → {r["career"]}' for r in reviews),
                   dictionary_skills=len(dictionary),
                   before=summarize(baseline_jobs, read_csv(old / "vacancy_skills.csv")),
                   after=after)
    report = json.dumps(summary, ensure_ascii=False, indent=2)
    (destination / "cleaning_quality.json").write_text(report + "\n", encoding="utf-8")
    print(report)


COUNTY_BY_CODE = dict(zip(CITIES, COUNTIES))

if __name__ == "__main__":
    main()
