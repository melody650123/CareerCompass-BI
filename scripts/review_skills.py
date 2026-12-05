"""Build the reviewed skill revision of the 2026-12-04 Career Compass snapshot."""

from collections import Counter
from pathlib import Path
import hashlib
import json
import re

from clean_jobs import normalized, write_csv
from clean_jobs_v2 import read_csv

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/processed/20261204-235434"
DESTINATION = BASE.with_name(BASE.name + "-skills-reviewed")
INPUTS = ("vacancies_market.csv", "skill_dictionary.csv", "vacancy_skills.csv")
MISSING_TERM = "字典缺少標準詞"
MISSING_ALIAS = "已有技能但漏掉別名或寫法"
DUTIES_ONLY = "原文只有技術職責，未指明工具"
NO_EVIDENCE = "可用文字未見可確認技能"
PENDING = "證據不足，待複核"
KINDS = {
    "windows_server": ("Windows Server", ("Windows伺服器",), "具名工具"),
    "vmware": ("VMware", (), "具名工具"),
    "fortigate": ("FortiGate", (), "具名工具"),
    "active_directory": ("Active Directory", ("AD Server", "微軟AD網域"), "具名工具"),
    "tcp_ip": ("TCP/IP", ("TCP / IP",), "技術能力"),
    "iso_27001": ("ISO 27001", ("ISO27001", "ISO-27001"), "標準或證照"),
    "iso_27001_auditor": ("ISO 27001 稽核員資格", ("ISO 27001 LA", "ISO 27001 內部稽核員"), "標準或證照"),
    "vulnerability_scanning": ("弱點掃描", (), "技術能力"),
}
CANDIDATES = re.compile(
    r"(?<![a-z0-9_])(?:Windows\s+Server|FortiGate|VMware|Active\s+Directory|"
    r"TCP\s*/\s*IP|ISO\s*[-/]?\s*27001)(?![a-z0-9_])", re.I
)
# A reviewed source locator can be qualified with a second phrase on the same
# line. Selectors are evidence locators for this snapshot, not global synonyms.
WINDOWS = ("windows_server", r"Windows\s+Server")
VMWARE = ("vmware", r"VMware")
FORTIGATE = ("fortigate", r"FortiGate")
TCP = ("tcp_ip", r"TCP\s*/\s*IP")
ISO = ("iso_27001", r"ISO\s*[-/]?\s*27001(?!\d)")
AD = ("active_directory", r"Active\s+Directory")
# Default label for contextual mentions and alternatives is 未標示.
REVIEWED = {
    "933695-14325607": [WINDOWS],
    "86369-14815963": [ISO],
    "933695-14314397": [WINDOWS],
    "1730-14825569": [FORTIGATE],
    "244789-14785759": [TCP],
    "516228-14798581": [VMWARE, WINDOWS],
    "244789-14781961": [WINDOWS],
    "2374573-14773703": [ISO],
    "971137-14796341": [TCP],
    "2680487-14819737": [WINDOWS],
    "879514-14805115": [ISO],
    "993018-14752285": [TCP],
    "154209-14853507": [VMWARE],
    "2465065-12911123": [FORTIGATE],
    "154209-14822203": [VMWARE, WINDOWS, ("active_directory", r"(?<=、)AD(?=與企業網路)")],
    "2456585-14859059": [VMWARE],
    "610587-14596809": [WINDOWS, ("linux", r"Liunx(?=\s*為主)")],
    "150084-14528977": [ISO],
    "24688-14823389": [ISO],
    "1163827-14246841": [TCP],
    "635289-14788459": [VMWARE],
    "1984-14782981": [WINDOWS],
    "118461-14846049": [FORTIGATE, WINDOWS, ("active_directory", r"(?<=Server\()AD(?=,\s*DC\))")],
    "118461-14841675": [FORTIGATE, WINDOWS, ("active_directory", r"(?<=Server\()AD(?=,\s*DC\))")],
    "506203-14859261": [VMWARE, WINDOWS, (*ISO, "加分", "job_detail", "加分條件")],
    "2357513-14850405": [FORTIGATE, ISO],
    "132911-14799259": [(*ISO, "加分", "job_detail", "管理知識者佳")],
    "73250-14843731": [(*ISO, "加分")],
    "132911-14799615": [(*ISO, "加分", "job_detail", "相關知識者佳")],
    "178635-14735687": [WINDOWS],
    "2472907-14858589": [VMWARE, ("active_directory", r"AD\s+Server")],
    "178635-14736095": [TCP, VMWARE, WINDOWS, AD],
    "901261-14806781": [TCP],
    "89474-14722809": [ISO],
    "1200013-14797133": [("active_directory", r"AD\s+Server")],
    "108837-14792139": [TCP],
    "814810-14779589": [
        ("windows_server", r"Windows伺服器"), ("active_directory", r"微軟AD網域"),
        (*FORTIGATE, "加分"), ISO,
    ],
    "81034-14782603": [("iso_27001_auditor", r"ISO\s+27001\s+LA")],
    "81034-14782611": [("iso_27001_auditor", r"ISO\s+27001\s+內部稽核員", "加分")],
    "1076927-14854925": [("vulnerability_scanning", r"弱點掃描")],
    "36408-14842971": [
        ("csharp", r"C#", "未標示", "title"), ("dotnet", r"\.NET", "未標示", "title"),
    ],
}
SECONDARY = {
    "50797-14783749": (DUTIES_ONLY, "原文明示交換器及防火牆維運，未指明產品或品牌。"),
    "2436739-14401629": (DUTIES_ONLY, "機房、設備維護及備份工作有描述，未指明工具。"),
    "104826-14690615": (DUTIES_ONLY, "ERP 為泛稱，原文不足以推定特定 ERP 產品。"),
    "59297-14856069": (DUTIES_ONLY, "POS 為系統類別，徵才活動資訊與技能無關。"),
    "421581-14461841": (PENDING, "Oracle EDI 只足以辨識廠牌及系統脈絡，未證明 Oracle Database。"),
    "38782-14604487": (DUTIES_ONLY, "原文列後端、AI 和 App 等多項職責並附其他網址，現有文字未指明工具。"),
    "2469555-14800729": (DUTIES_ONLY, "虛擬平台、防火牆等為泛稱，未指明產品。"),
    "1076927-14854925": (MISSING_TERM, "明示執行弱點掃描。此次僅加入已複核的標準能力詞。"),
    "36408-14842971": (MISSING_ALIAS, "職稱直接寫 C# .NET，原擷取只查工作內容，屬來源欄位漏辨識。"),
}
REJECTIONS = {
    "1730-14825569": "FortiGate 與 Palo Alto 是維運情境中的列舉，FortiGate 保留一般提及。",
    "610587-14596809": "Windows Server or Liunx 為替代環境。Liunx 只在這筆有證據的刊登對應 Linux。",
    "421581-14461841": "排除 Oracle Database 推定。Oracle EDI 不等於資料庫產品名稱。",
    "178635-14735687": "同段 Oracle 沒有 Database 或 DB 上下文，維持待確認。",
    "132911-14799615": "ISO270011 不當作標準別名。本筆只採另句的正確 ISO27001。",
    "2472907-14858589": "Fortinet 是品牌名稱，沒有產品型號證據，不推定為 FortiGate。",
    "81034-14782603": "ISO 27001 LA 是多項可擇一證照中的舉例，僅一般提及，未計為必備。",
    "81034-14782611": "內部稽核員資格獨立於標準實務；原文為證照擇一的加分項。",
    "178635-14736095": "句尾尤佳描述虛擬化、備份或資安經驗，未沿用至前面的 Windows Server 與 AD。",
    "118461-14841675": "Cisco Switch 是品牌加設備類型。本次沒有複核所有 Cisco 語境，未擴張為全域別名。",
}
LINK_FIELDS = (
    "vacancy_id", "skill_id", "requirement", "matched_alias", "required_evidence",
    "preferred_evidence", "mention_evidence", "source_field", "source_file", "source_row",
)
AUDIT_FIELDS = (
    "vacancy_id", "occupation_group", "baseline_unrecognized", "review_status",
    "reason", "evidence_field", "source_file", "source_row", "accepted_skill_ids", "decision_note",
)


def evidence(job, pattern, source_field, context):
    # Keep original field values intact; locate on the clean source text and
    # record only the sentence containing the exact observed match.
    original = job[source_field]
    sentences = re.split(r"[\r\n。；;]+|(?<=\S)\s+(?=\d+[.)、])", original)
    for sentence in sentences:
        if context and context not in sentence:
            continue
        match = re.search(pattern, sentence, re.I)
        if match:
            return match.group(), sentence.strip()
    raise ValueError(f"No reviewed evidence for {job['vacancy_id']} / {pattern}")


def make_link(job, item):
    skill_id, pattern, *options = item
    requirement, source_field, context = (options + ["未標示", "job_detail", ""][len(options):])
    alias, excerpt = evidence(job, pattern, source_field, context)
    key = {"必要": "required_evidence", "加分": "preferred_evidence", "未標示": "mention_evidence"}[requirement]
    return {**dict.fromkeys(LINK_FIELDS, ""), "vacancy_id": job["vacancy_id"], "skill_id": skill_id,
            "requirement": requirement, "matched_alias": alias, key: excerpt, "source_field": source_field,
            "source_file": job["source_file"], "source_row": job["source_row"]}


def validate(jobs, dictionary, links):
    vacancies = {job["vacancy_id"] for job in jobs}
    skills = {row["skill_id"] for row in dictionary}
    pairs = {(link["vacancy_id"], link["skill_id"]) for link in links}
    if len(vacancies) != len(jobs) or len(skills) != len(dictionary) or len(pairs) != len(links):
        raise ValueError("Duplicate posting, skill, or posting–skill key")
    if any(v not in vacancies or s not in skills for v, s in pairs):
        raise ValueError("Orphan posting–skill link")
    return Counter(v for v, s in pairs)


def main():
    market, dictionary, baseline_links = (read_csv(BASE / name) for name in INPUTS)
    baseline = validate(market, dictionary, baseline_links)
    if (len(market), len(baseline), len(baseline_links)) != (364, 141, 400):
        raise ValueError("Unexpected baseline snapshot")
    jobs = {job["vacancy_id"]: job for job in market}
    core_unmatched = {v for v, j in jobs.items() if v not in baseline and CANDIDATES.search(normalized(j["job_detail"]))}
    reviewed_ids = {"twjobs-" + item for item in REVIEWED.keys() | SECONDARY.keys()}
    if len(core_unmatched) != 19 or not core_unmatched <= reviewed_ids or not reviewed_ids <= jobs.keys():
        raise ValueError("Reviewed cohort is incomplete")
    links = [dict(link, source_field="job_detail", source_file=jobs[link["vacancy_id"]]["source_file"],
                  source_row=jobs[link["vacancy_id"]]["source_row"]) for link in baseline_links]
    existing = {(link["vacancy_id"], link["skill_id"]) for link in links}
    accepted = {}
    for suffix, items in REVIEWED.items():
        job = jobs["twjobs-" + suffix]
        additions = [make_link(job, item) for item in items]
        for link in additions:
            key = link["vacancy_id"], link["skill_id"]
            if key in existing:
                raise ValueError(f"Unexpected existing link {key}")
            existing.add(key)
        links.extend(additions)
        accepted[job["vacancy_id"]] = additions

    dictionary = [dict(row, evidence_kind="") for row in dictionary]
    for key, (name, aliases, kind) in KINDS.items():
        dictionary.append({"skill_id": key, "skill_name": name, "aliases": "|".join((name, *aliases)),
                           "evidence_kind": kind})
    for row in dictionary:
        if row["skill_id"] == "linux":
            # Record the audited observed variant without making a global ambiguous acronym a synonym.
            row["aliases"] += "|Liunx"

    after = validate(market, dictionary, links)
    role_totals = Counter(row["occupation_group"] for row in market)
    roles = []
    for group, total in role_totals.most_common():
        ids = [j["vacancy_id"] for j in market if j["occupation_group"] == group]
        before_n, after_n = sum(v in baseline for v in ids), sum(v in after for v in ids)
        roles.append({"occupation_group": group, "postings": total, "before_recognized": before_n,
                      "after_recognized": after_n, "before_coverage": round(before_n / total, 6),
                      "after_coverage": round(after_n / total, 6)})

    audit = []
    for vacancy_id, job in jobs.items():
        suffix = vacancy_id.removeprefix("twjobs-")
        added = accepted.get(vacancy_id, [])
        reviewed = vacancy_id in reviewed_ids
        if vacancy_id in baseline and not reviewed:
            continue
        default_reason = MISSING_TERM if added else PENDING
        notes = []
        if any(link["skill_id"] == "linux" for link in added):
            notes.append(MISSING_ALIAS + "：Liunx 經該列原文確認為 Linux。")
        if suffix in REJECTIONS:
            notes.append(REJECTIONS[suffix])
        reason, note = SECONDARY.get(suffix, (default_reason, ""))
        if note:
            notes.append(note)
        sources = sorted({link["source_field"] for link in added})
        audit.append(dict(vacancy_id=vacancy_id, occupation_group=job["occupation_group"],
                          baseline_unrecognized=int(vacancy_id not in baseline),
                          review_status="已複核" if reviewed else "待查", reason=reason,
                          evidence_field="|".join(sources) if sources else ("job_detail" if reviewed else ""),
                          source_file=job["source_file"], source_row=job["source_row"],
                          accepted_skill_ids="|".join(link["skill_id"] for link in added),
                          decision_note=" ".join(notes)))

    ranked = sorted(Counter(x["skill_id"] for x in links).items(), key=lambda x: (-x[1], x[0]))
    unresolved = [a for a in audit if a["baseline_unrecognized"] and a["reason"] == PENDING]
    summary = {
        "snapshot": BASE.name, "posts": len(market), "reviewed_core": len(core_unmatched),
        "reviewed_original_unrecognized": sum(a["baseline_unrecognized"] and a["review_status"] == "已複核" for a in audit),
        "reviewed_all": len(reviewed_ids), "unreviewed": sum(a["review_status"] == "待查" for a in audit),
        "reviewed_pending": sum(a["review_status"] == "已複核" for a in unresolved),
        "before_recognized": len(baseline), "after_recognized": len(after),
        "before_links": len(baseline_links), "after_links": len(links),
        "after_skill_kinds": len(ranked), "dictionary_size": len(dictionary),
        "requirements": dict(Counter(x["requirement"] for x in links)),
        "top10": ranked[:10], "by_role": roles,
        "source_sha256": {name: hashlib.sha256((BASE / name).read_bytes()).hexdigest() for name in INPUTS},
    }
    DESTINATION.mkdir(exist_ok=True)
    write_csv(DESTINATION / INPUTS[0], list(market[0]), [dict(row, skill_count=after[row["vacancy_id"]]) for row in market])
    write_csv(DESTINATION / INPUTS[1], list(dictionary[0]), dictionary)
    write_csv(DESTINATION / INPUTS[2], LINK_FIELDS, links)
    write_csv(DESTINATION / "skill_review.csv", AUDIT_FIELDS, audit)
    write_csv(DESTINATION / "skill_coverage_by_role.csv", list(roles[0]), roles)
    (DESTINATION / "skill_review_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
