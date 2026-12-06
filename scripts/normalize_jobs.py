"""Classify a nationwide snapshot and reconcile it with the V1 cohort."""
import argparse
from collections import Counter
import csv
from itertools import product
import hashlib
import json
import re

import job_fields as fields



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
    if NON_IT.search(title) or re.search(fields.OTHER, title, re.I):
        return "其他", "其他職務", "職稱指向其他職務"
    role, evidence = fields.classify(title, detail, code)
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


def normalize_job(row, entry, index, key, taxonomy):
    job_id = f"twjobs-{key[1]}-{key[2]}" if key[0] == "hire" else (
        "twjobs-" + hashlib.sha256(repr(key).encode("utf-8")).hexdigest())
    job = fields.clean_row(row, entry, index, job_id, taxonomy)
    title, detail, code = job["title"] or "", job["job_detail"] or "", job["occupation_code"]
    role, subgroup, evidence = role_for(title, detail, code if code in taxonomy else None)
    raw_city = fields.normalized(row.get("CITYNAME"))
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
    job.update(career=role,
               career_subgroup=subgroup, career_evidence=evidence, needs_review=int(role == "待確認"),
               city=city, district=district, raw_location=raw_city, query_city=entry["city"],
               query_occupation=entry["jobno"], scope_reason=scope,
               salary_comparable=int(comparable))
    return job


