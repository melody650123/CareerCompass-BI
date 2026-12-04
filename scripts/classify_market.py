"""Add a market-analysis occupation taxonomy to an existing V2 snapshot."""
import argparse
from collections import Counter
import json
import re

from clean_jobs_v2 import BASELINE, read_csv, v1
from check_quality import FIELDS

SOFTWARE = "軟體與應用程式開發"
DATA_AI = "資料分析與人工智慧"
SYSTEMS = "資訊系統與系統分析"
DESIGN = "UI/UX 與數位設計"
PLATFORM = "資料庫與雲端技術"
NETWORK = "資訊安全與網路管理"
SUPPORT = "資訊維運與技術支援"
PROJECT = "資訊專案與產品管理"
OTHER = "其他資訊相關職務"
UNKNOWN = "未分類職務"

# A title rule describes the job itself. Technical terms alone are not roles.
TITLE_RULES = [
    (SOFTWARE, "全端開發", r"全端|full[ -]?stack"),
    (SOFTWARE, "前端開發", r"前端|網頁切版|front[ -]?end"),
    (SOFTWARE, "後端開發", r"後端|back[ -]?end|伺服器端開發"),
    (SOFTWARE, "行動應用開發", r"(?:行動應用|android|ios|flutter|mobile(?: app)?|app)\s*(?:開發|工程師|developer|engineer)"),
    (SOFTWARE, "韌體與嵌入式開發", r"韌體|firmware|嵌入式|embedded (?:software|engineer)"),
    (SOFTWARE, "軟體開發與測試", r"軟體(?:開發|工程師|測試|程式)|程式設計師|software (?:developer|engineer|tester)|qa engineer|區塊鏈架構師"),
    (DATA_AI, "資料分析", r"(?:資料|數據|商業智慧)分析(?:師|工程師)|\b(?:data|bi) analyst\b"),
    (DATA_AI, "AI 與機器學習", r"(?:人工智慧|機器學習|深度學習|ai\s*(?:軟體|系統|提示)?|大型語言模型資料)(?:工程師|設計師)|\b(?:ai|ml|machine learning|prompt|mlops) engineer\b|\bllm data engineer\b"),
    (SYSTEMS, "系統分析", r"系統分析(?:師|工程師)|\bsystems? analyst\b"),
    (SYSTEMS, "企業與製造資訊系統", r"\b(?:erp|mes|cim)\b\s*(?:資訊|系統)?(?:工程師|專員)|mis\s*/?\s*系統開發|電子簽核|自動化系統開發"),
    (DESIGN, "介面與使用者體驗設計", r"\b(?:ui|ux)(?:\s*[/&]\s*(?:ui|ux))?\s*(?:設計|designer|researcher)|(?:使用者介面|使用者體驗|互動)設計師"),
    (DESIGN, "網頁與數位設計", r"網頁設計師|數位設計師|web designer"),
    (PLATFORM, "資料工程與資料庫", r"資料庫(?:管理|工程師)|資料工程師|數據工程師|\betl\b|\bdba\b|\bdata engineer\b"),
    (PLATFORM, "雲端平台與基礎設施", r"雲端(?:平台)?工程師|\b(?:devops|cloud) engineer\b|\bsite reliability engineer\b"),
    (NETWORK, "資訊安全", r"資安(?:服務|助理)?(?:工程師|專員|分析師)|資訊安全(?:助理)?(?:專員|工程師|顧問師)|\bsecurity (?:engineer|analyst)\b"),
    (NETWORK, "網路管理與工程", r"網管|網路(?:管理|系統|技術)?\s*工程師|網路管理|\b(?:network|noc) engineer\b"),
    (SUPPORT, "設備與使用者支援", r"資訊(?:硬體)?(?:助理|設備管理)|技術支援工程師|\b(?:help ?desk|desktop support)\b"),
    (SUPPORT, "系統維運", r"系統(?:管理|維護|支援)工程師|資訊維運工程師|\bit\s*維運工程師|\bsystems? administrator\b"),
    (PROJECT, "資訊專案與產品管理", r"專案(?:經理|管理師|管理專員)|軟體專案|產品經理|\b(?:project|product) manager\b"),
    (OTHER, "稽核、技術業務與培訓", r"電腦審計|資訊服務業務|軟體講師|資訊講師|業務工程師"),
]

# Narrow duties are only applied when the posting's original code is broad.
DUTY_RULES = [
    (NETWORK, "資訊安全", r"(?=.*(?:資安事件|弱點掃描|防火牆規則))(?=.*(?:監控|分析|處理|維護))"),
    (SUPPORT, "設備與使用者支援", r"(?=.*(?:電腦設備|資訊設備|軟硬體))(?=.*(?:故障排除|使用者支援|障礙排除))"),
]

CODE_RULES = {
    "080202": (SOFTWARE, "軟體與韌體設計"),
    "080203": (SOFTWARE, "網路軟體開發"),
    "080204": (SOFTWARE, "遊戲軟體開發"),
    "080205": (SOFTWARE, "通訊軟體開發"),
    "080304": (SOFTWARE, "網際網路程式開發"),
    "080301": (SYSTEMS, "MIS 程式與應用系統"),
    "080308": (SYSTEMS, "企業與製造資訊系統"),
    "050313": (DESIGN, "網頁與數位設計"),
    "080103": (PLATFORM, "資料工程與資料庫"),
    "080104": (NETWORK, "資訊安全"),
    "080309": (NETWORK, "網路管理與工程"),
    "080306": (NETWORK, "MIS 與網路管理"),
    "080307": (NETWORK, "網路管理主管"),
    "080105": (SUPPORT, "資訊助理"),
    "080106": (SUPPORT, "資訊設備管理"),
    "080303": (SUPPORT, "系統操作"),
    "080201": (PROJECT, "軟體專案主管"),
    "080101": (PROJECT, "資訊部門管理"),
    "080102": (PROJECT, "電子商務技術管理"),
    "080305": (OTHER, "演算法開發"),
    "040302": (OTHER, "統計與精算相關"),
}
PREVIOUS_ROLES = {
    "前端工程師": (SOFTWARE, "前端開發"),
    "後端工程師": (SOFTWARE, "後端開發"),
    "行動 App 工程師": (SOFTWARE, "行動應用開發"),
    "資料分析師": (DATA_AI, "資料分析"),
    "AI 工程師": (DATA_AI, "AI 與機器學習"),
    "系統分析師": (SYSTEMS, "系統分析"),
    "UI/UX 設計師": (DESIGN, "介面與使用者體驗設計"),
}
BROAD_CODES = {"080190", "080302", "080305"}
NEW_FIELDS = ["occupation_group", "occupation_subgroup", "classification_basis", "classification_status"]
GROUPS = (SOFTWARE, DATA_AI, SYSTEMS, DESIGN, PLATFORM, NETWORK, SUPPORT, PROJECT, OTHER, UNKNOWN)


def classify(job, raw):
    title = v1.normalized(raw.get("OCCU_DESC"))
    detail = v1.normalized(raw.get("JOB_DETAIL"))
    code = job["occupation_code"]
    if re.search(r"招募|徵才", title):
        # Remove event banners before title matching while retaining the verbatim source field.
        title = re.sub(r"【[^】]*(?:徵才|就業博覽會)[^】]*】|「此為現場徵才活動職缺」", "", title)
    matches = [(group, sub, match.group()) for group, sub, pattern in TITLE_RULES
               if (match := re.search(pattern, title, re.I))]
    legacy = PREVIOUS_ROLES.get(job["career"])
    if legacy and not any(group == legacy[0] and sub == legacy[1] for group, sub, _ in matches):
        matches.append((*legacy, job["career_evidence"]))
    # LLM data engineering retains the documented AI role when the title explicitly states LLM.
    if legacy == (DATA_AI, "AI 與機器學習") and re.search(r"\bllm\b|大型語言模型", title, re.I):
        matches = [hit for hit in matches if hit[:2] != (PLATFORM, "資料工程與資料庫")]
    if re.search(r"ai\s*軟體工程師", title, re.I):
        matches = [hit for hit in matches if hit[:2] != (SOFTWARE, "軟體開發與測試")]
    if len({group for group, _, _ in matches}) > 1:
        return UNKNOWN, "", "多項職務證據：" + "；".join(f"{group}（{match}）" for group, _, match in matches), "待確認"
    if matches:
        group, sub, match = matches[0]
        return group, sub, f"職務證據：{match}；官方職類 {code}", "已分類"
    if code in BROAD_CODES:
        duties = [(group, sub) for group, sub, pattern in DUTY_RULES
                  if re.search(pattern, detail, re.I | re.S)]
        if len(duties) == 1:
            return *duties[0], f"工作內容具{duties[0][1]}職責；官方職類 {code}", "已分類"
    if code in CODE_RULES:
        return *CODE_RULES[code], f"官方職類 {code} {job['occupation_name']}；職稱未提供更明確方向", "依官方職類"
    return UNKNOWN, "", f"官方職類 {code} 涵蓋多種職務，職稱與內容證據不足", "待確認"


def dictionary():
    for group, sub, rule in TITLE_RULES:
        yield dict(rule_source="職稱", occupation_group=group, occupation_subgroup=sub, criterion=rule)
    for role, (group, sub) in PREVIOUS_ROLES.items():
        yield dict(rule_source="已保存的職務判定", occupation_group=group, occupation_subgroup=sub, criterion=role)
    for group, sub, rule in DUTY_RULES:
        yield dict(rule_source="工作內容", occupation_group=group, occupation_subgroup=sub, criterion=rule)
    for code, (group, sub) in CODE_RULES.items():
        yield dict(rule_source="官方職類", occupation_group=group, occupation_subgroup=sub, criterion=code)
    yield dict(rule_source="保留待確認", occupation_group=UNKNOWN, occupation_subgroup="",
               criterion="證據不足或明確證據跨多個大類")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"\d{8}-\d{6}", args.snapshot) or args.snapshot == BASELINE:
        parser.error("Specify a second-stage snapshot (YYYYMMDD-HHMMSS)")
    destination = v1.ROOT / "data/processed" / args.snapshot
    jobs = read_csv(destination / "vacancies_clean.csv")
    links = read_csv(destination / "vacancy_skills.csv")
    skills = read_csv(destination / "skill_dictionary.csv")
    _, originals = v1.read_snapshot(v1.ROOT / "data/raw" / args.snapshot)
    by_source = {(entry["file"], index): row for row, entry, index in originals}
    ids = {row["vacancy_id"] for row in jobs}
    skill_ids = {row["skill_id"] for row in skills}
    pairs = {(row["vacancy_id"], row["skill_id"]) for row in links}
    if (not jobs or len(ids) != len(jobs) or len(skill_ids) != len(skills)
            or len(pairs) != len(links)
            or any(job_id not in ids or skill_id not in skill_ids for job_id, skill_id in pairs)):
        raise ValueError("Invalid vacancy or skill table keys")
    skill_counts = Counter(row["vacancy_id"] for row in links)
    raw_fields = FIELDS + sorted({field for row, _, _ in originals for field in row} - set(FIELDS))
    raw_columns = {f"raw_{field}": field for field in raw_fields}
    if len({name.casefold() for name in [*jobs[0], *NEW_FIELDS, *raw_columns]}) != (
        len(jobs[0]) + len(NEW_FIELDS) + len(raw_columns)
    ):
        raise ValueError("Output field would overwrite an existing column")
    results = []
    metrics = {group: dict(vacancies=0, monthly_salary_samples=0, vacancies_with_recognized_skills=0)
               for group in GROUPS}
    for job in jobs:
        raw = by_source[job["source_file"], int(job["source_row"])]
        if (v1.cleaned(raw.get("URL_QUERY")) != job["source_job_url"]
                or v1.cleaned(raw.get("CJOB2_COUNT")) != job["occupation_code"]
                or skill_counts[job["vacancy_id"]] != int(job["skill_count"])):
            raise ValueError(f"Source or skill count mismatch: {job['vacancy_id']}")
        values = classify(job, raw)
        results.append(dict(job, **dict(zip(NEW_FIELDS, values)),
                            **{column: raw.get(field, "") for column, field in raw_columns.items()}))
        group = metrics[values[0]]
        group["vacancies"] += 1
        group["monthly_salary_samples"] += job["salary_unit"] == "月薪" and job["salary_comparable"] == "1"
        group["vacancies_with_recognized_skills"] += skill_counts[job["vacancy_id"]] > 0
    for group in metrics.values():
        count = group["vacancies"]
        group["skill_recognition_coverage"] = (
            round(group["vacancies_with_recognized_skills"] / count, 6) if count else None)
    report = dict(
        snapshot=args.snapshot, vacancies=len(results), unchanged_fields=list(jobs[0]),
        added_classification_fields=NEW_FIELDS, added_verbatim_source_fields=raw_columns,
        previous_classification=Counter(row["career"] for row in jobs),
        classification_status=Counter(row["classification_status"] for row in results),
        occupation_groups=metrics, skill_ids=len(skill_ids), skill_links=len(pairs),
        skill_recognition_coverage=round(len(skill_counts) / len(jobs), 6))
    v1.write_csv(destination / "vacancies_market.csv", list(results[0]), results)
    v1.write_csv(destination / "occupation_dictionary.csv",
                 ["rule_source", "occupation_group", "occupation_subgroup", "criterion"], dictionary())
    (destination / "market_classification_quality.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
