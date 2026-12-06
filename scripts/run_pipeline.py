"""Build the frozen V1.0 dataset from its official XML and reviewed evidence."""
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit, parse_qs
import json

import job_fields as fields
import normalize_jobs as cleaning
from classify_market import classify, NEW_FIELDS

ROOT = fields.ROOT
SNAPSHOT = "20261204-235434"
RULES = ROOT / "data/rules"
OUTPUT = ROOT / "data/processed" / (SNAPSHOT + "-skills-reviewed")
COLUMNS = """vacancy_id title company occupation_code occupation_name occupation_group occupation_subgroup
classification_status city district work_type work_time job_detail openings education experience experience_min_months
pay_method salary_unit salary_type salary_terms salary_min salary_max salary_midpoint_estimate salary_comparable
skill_count updated_date deadline_date deadline_status source_job_url source_file source_row""".split()


def build():
    taxonomy, originals = fields.read_snapshot(ROOT / "data/raw" / SNAPSHOT)
    winners = {}
    for raw, request, index in originals:
        key = fields.stable_key(raw)
        if key not in winners or raw["TRANDATE"] > winners[key][0]["TRANDATE"]:
            winners[key] = raw, request, index
    jobs = {}
    role_rules = {r["vacancy_id"]: r for r in cleaning.read_csv(RULES / "role_reviews.csv")}
    skill_dictionary = cleaning.read_csv(RULES / "skill_dictionary.csv")
    aliases, matcher = fields.skill_matcher(fields.SKILLS | cleaning.EXTRA_SKILLS)
    links = []
    audit = []
    for key, (raw, request, index) in winners.items():
        job = cleaning.normalize_job(raw, request, index, key, taxonomy)
        if not job["scope_reason"].startswith("納入"):
            continue
        vid = job["vacancy_id"]
        job.update(zip(NEW_FIELDS, classify(job, raw)))
        if vid in role_rules:
            rule = role_rules[vid]
            if rule["previous_group"] != job["occupation_group"] or rule["evidence"] not in job["job_detail"]:
                raise ValueError(f"Review no longer matches {vid}")
            job.update(occupation_group=rule["occupation_group"], occupation_subgroup=rule["occupation_subgroup"],
                       classification_basis=rule["evidence"], classification_status="已分類")
        audit.append({k: job[k] for k in ["vacancy_id","title","occupation_code",*NEW_FIELDS,"source_file","source_row"]})
        for link in cleaning.skill_links(vid, job["job_detail"], aliases, matcher):
            links.append(dict(link, source_field="job_detail", source_file=request["file"], source_row=index))
        jobs[vid] = job
    links.extend(cleaning.read_csv(RULES / "skill_reviews.csv"))
    if role_rules.keys() - jobs.keys():
        raise ValueError("Unknown reviewed posting")
    ids = {r["skill_id"] for r in skill_dictionary}
    pairs = set()
    for link in links:
        vid, sid = link["vacancy_id"], link["skill_id"]
        source = jobs[vid][link["source_field"]].casefold()
        excerpts = [link[k].casefold() for k in ("required_evidence","preferred_evidence","mention_evidence") if link[k]]
        if (sid not in ids or (vid,sid) in pairs or not excerpts or any(e not in source for e in excerpts)
                or not any(link["matched_alias"].casefold() in e for e in excerpts)
                or str(jobs[vid]["source_row"]) != str(link["source_row"]) or jobs[vid]["source_file"] != link["source_file"]):
            raise ValueError(f"Invalid link {vid} / {sid}")
        pairs.add((vid,sid))
    counts = Counter(v for v,s in pairs)
    for vid, job in jobs.items():
        job["skill_count"] = counts[vid]
    monthly = [j["salary_midpoint_estimate"] for j in jobs.values() if j["salary_unit"]=="月薪" and j["salary_comparable"]]
    employers = {parse_qs(urlsplit(j["source_job_url"]).query)["EMPLOYER_ID"][0] for j in jobs.values()}
    totals = len(jobs),len(employers),sum(j["openings"] for j in jobs.values()),len(monthly),median(monthly)
    if totals != (364,240,807,158,40000) or len(ids)!=len(skill_dictionary):
        raise ValueError(f"Snapshot validation failed: {totals}")
    OUTPUT.mkdir(parents=True,exist_ok=True)
    def export(name, rows):
        fields.write_csv(OUTPUT/name,list(rows[0]),rows)
    export("vacancies_market.csv",[{k:j[k] for k in COLUMNS} for j in jobs.values()])
    export("skill_dictionary.csv",skill_dictionary)
    export("vacancy_skills.csv",links)
    export("classification_audit.csv",audit)
    groups = Counter(j["occupation_group"] for j in jobs.values())
    matched = Counter(jobs[v]["occupation_group"] for v in counts)
    export("skill_coverage_by_role.csv",[dict(occupation_group=g,postings=n,recognized=matched[g],coverage=round(matched[g]/n,6)) for g,n in groups.items()])
    summary = dict(postings=len(jobs),companies=len(employers),openings=int(totals[2]),valid_monthly=len(monthly),
                   midpoint_median=int(totals[4]),dictionary_size=len(ids),links=len(pairs),recognized=len(counts),
                   coverage=round(len(counts)/len(jobs),6),requirements=dict(Counter(r["requirement"] for r in links)))
    (OUTPUT/"skill_review_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print(summary)

if __name__ == "__main__":
    build()
