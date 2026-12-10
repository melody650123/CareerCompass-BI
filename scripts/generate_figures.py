"""Generate static portfolio figures from the published Career Compass snapshot."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import median
from urllib.parse import parse_qs, urlsplit

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import MaxNLocator, PercentFormatter

from job_fields import read_snapshot, stable_key
from run_pipeline import OUTPUT, ROOT, SNAPSHOT


INK = "#241936"
MUTED = "#625779"
PURPLE = "#6E48A6"
PALETTE = ["#543387", "#8763B7", "#B7A0D9", "#D6C6E9", "#496B98", "#318176", "#B46B42"]
SOURCE = f"資料來源  台灣就業通 {SNAPSHOT[:4]}-{SNAPSHOT[4:6]}-{SNAPSHOT[6:8]} 快照"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def configure_font(path):
    if path:
        font_manager.fontManager.addfont(path)
        name = font_manager.FontProperties(fname=path).get_name()
    else:
        candidates = ("Microsoft JhengHei", "Noto Sans TC", "Noto Sans CJK TC", "PingFang TC")
        available = set(font_manager.get_font_names())
        name = next((candidate for candidate in candidates if candidate in available), None)
        if not name:
            raise SystemExit("Install a Traditional Chinese font or pass --font PATH.")
    plt.rcParams.update({
        "font.family": name, "font.size": 11, "axes.labelcolor": INK,
        "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.spines.bottom": False,
        "axes.axisbelow": True, "grid.color": "#EAE3F3", "axes.unicode_minus": False,
    })


def figure(title, subtitle, width=10, height=5.6, **kwargs):
    fig, axes = plt.subplots(figsize=(width, height), layout="constrained", **kwargs)
    fig.get_layout_engine().set(rect=(0.025, 0.09, 0.95, 0.88))
    fig.suptitle(title, x=0.035, y=0.96, ha="left", fontsize=21, fontweight="bold")
    fig.text(0.035, 0.033, f"{SOURCE}  ｜  {subtitle}", color=MUTED, fontsize=10)
    return fig, axes


def save(fig, output, filename):
    fig.savefig(output / f"{filename}.png", dpi=145, facecolor="white")
    plt.close(fig)


def horizontal(output, filename, title, subtitle, labels, values, unit, *, annotations=None, percent=False):
    fig, ax = figure(title, subtitle, height=max(4.4, 2.2 + 0.33 * len(labels)))
    bars = ax.barh(labels, values, color=[PURPLE] + ["#A58ACB"] * (len(labels) - 1), height=0.63)
    ax.bar_label(bars, annotations or [str(value) for value in values], padding=5)
    ax.invert_yaxis()
    ax.set(xlabel=unit, xlim=(0, 1.14 if percent else max(values) * 1.32))
    if percent:
        ax.xaxis.set_major_formatter(PercentFormatter(1))
    else:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="x")
    save(fig, output, filename)


def monthly(job):
    return job["salary_unit"] == "月薪" and job["salary_comparable"] == "1"


def midpoint(job):
    return float(job["salary_midpoint_estimate"])


def salary_status(job):
    if monthly(job):
        return "完整可比較月薪"
    if job["salary_unit"] == "月薪" and float(job["salary_min"] or 0) > 0 and not float(job["salary_max"] or 0):
        return "僅揭露月薪下限"
    if job["salary_type"] == "依條件核薪":
        return "條件核薪"
    if job["salary_unit"] == "時薪":
        return "時薪"
    if not any(job[key] for key in ("salary_unit", "salary_type", "salary_terms")):
        return "未揭露"
    return "其他狀態"


def experience_group(job):
    value = job["experience_min_months"]
    if not value:
        return "未判定" if job["experience"] else "未知"
    months = int(value)
    if months == 0:
        return "無最低經驗"
    if months <= 12:
        return "1 年內"
    if months <= 36:
        return "逾 1 至 3 年"
    return "逾 3 年"


def plot_scatter(output, groups, count):
    qualified = []
    omitted = []
    for name, jobs in groups.items():
        midpoints = [midpoint(job) for job in jobs if monthly(job)]
        if len(midpoints) < 7:
            omitted.append((name, len(midpoints)))
        else:
            qualified.append((name, len(jobs), median(midpoints), sum(int(job["openings"]) for job in jobs), len(midpoints)))
    fig, (ax, key) = figure(
        "職務需求與刊登月薪", f"全快照 {count} 筆。氣泡面積與名額成正比，月薪樣本至少 7 筆。",
        width=11.6, ncols=2, gridspec_kw={"width_ratios": [1.5, 1]},
    )
    for index, (name, jobs, pay, openings, sample) in enumerate(qualified, 1):
        ax.scatter(jobs, pay, s=max(openings, 1) * 2.6, color=PALETTE[(index - 1) % len(PALETTE)],
                   alpha=0.83, linewidths=1, edgecolors="white")
        ax.annotate(str(index), (jobs, pay), xytext=(0, 13), textcoords="offset points",
                    ha="center", fontweight="bold")
        key.text(0, 0.90 - index * 0.092, f"{index}  {name}（月薪 n={sample}）", fontsize=10)
    ax.set(xlabel="唯一刊登（筆）", ylabel="刊登月薪中點中位數（NT$）")
    ax.margins(x=0.13, y=0.27)
    ax.grid()
    key.set_axis_off()
    key.text(0, 0.94, "氣泡編號與有效月薪樣本", fontsize=12, fontweight="bold")
    key.text(0, 0.25, "未達門檻", fontsize=11, fontweight="bold")
    for index, (name, n) in enumerate(omitted):
        key.text(0, 0.19 - index * 0.057, f"{name}（n={n}）", fontsize=10)
    save(fig, output, "03-demand-salary")


def plot_salary(output, jobs, valid):
    bins = Counter(int(midpoint(job) // 10000) for job in valid)
    starts = list(range(min(bins), max(bins) + 1))
    fig, ax = figure("有效月薪的刊登中點分布", f"有效月薪 n={len(valid)}；左含右不含，僅含完整可比較月薪。")
    bars = ax.bar(starts, [bins[x] for x in starts], width=0.94, color=PURPLE, align="edge")
    ax.bar_label(bars, padding=4)
    ax.set(xticks=[x + .47 for x in starts], xticklabels=[f"{x}–<{x + 1}" for x in starts],
           xlabel="刊登月薪區間中點（萬元）", ylabel="唯一刊登（筆）", ylim=(0, max(bins.values()) * 1.18))
    ax.grid(axis="y")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    save(fig, output, "04-salary-distribution")

    counts = Counter(map(salary_status, jobs))
    order = ["完整可比較月薪", "僅揭露月薪下限", "條件核薪", "時薪", "未揭露", "其他狀態"]
    statuses = [name for name in order if counts[name]]
    fig, ax = figure("刊登薪資揭露狀態", f"全部唯一刊登 n={len(jobs)}；類別互斥。", height=4.9)
    wedges, _ = ax.pie([counts[name] for name in statuses], colors=[PALETTE[i] for i, _ in enumerate(statuses)],
                       startangle=90, wedgeprops={"width": 0.31, "edgecolor": "white"})
    ax.text(0, 0.05, str(len(jobs)), ha="center", fontsize=26, fontweight="bold")
    ax.text(0, -0.22, "筆唯一刊登", ha="center", color=MUTED)
    ax.legend(wedges, [f"{name}  {counts[name]} 筆（{counts[name] / len(jobs):.1%}）" for name in statuses],
              bbox_to_anchor=(0.95, 0.5), loc="center left", frameon=False, labelspacing=1.1)
    save(fig, output, "05-salary-disclosure")


def plot_qualifications(output, groups, count):
    fig, axes = figure("各職務的學歷與最低經驗組成", f"全部唯一刊登 n={count}；各列分母為該職務刊登。",
                       width=12.5, height=5.9, ncols=2, sharey=True)
    labels = [f"{name}（n={len(jobs)}）" for name, jobs in groups.items()]
    series = (
        ("最低學歷", ["碩士", "大學", "專科", "高中", "高職", "不拘", "未知"], lambda job: job["education"] or "未知"),
        ("工作經驗", ["無最低經驗", "1 年內", "逾 1 至 3 年", "逾 3 年", "未判定", "未知"], experience_group),
    )
    for ax, (title, categories, classify) in zip(axes, series):
        counts = [Counter(map(classify, jobs)) for jobs in groups.values()]
        order = categories + sorted(set().union(*(row.keys() for row in counts)) - set(categories))
        left = [0.0] * len(labels)
        for i, label in enumerate(order):
            portions = [row[label] / len(jobs) for row, jobs in zip(counts, groups.values())]
            if any(portions):
                ax.barh(labels, portions, left=left, label=label, color=PALETTE[i % len(PALETTE)], height=0.62)
                left = [offset + portion for offset, portion in zip(left, portions)]
        ax.set(title=title, xlim=(0, 1), xticks=[0, 0.25, 0.5, 0.75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=3, frameon=False, fontsize=9)
    axes[0].invert_yaxis()
    save(fig, output, "06-qualifications")


def plot_skills(output, groups, jobs_by_id, dictionary, links):
    by_skill = defaultdict(set)
    for link in links:
        by_skill[link["skill_id"]].add(link["vacancy_id"])
    ranked = sorted(by_skill, key=lambda skill: (-len(by_skill[skill]), skill))
    top = ranked[:10]
    count = len(jobs_by_id)
    horizontal(output, "07-skill-top10", "技能提及前十名", f"分母為全部 {count} 筆唯一刊登；同一技能每筆只計一次。",
               [dictionary[key] for key in top], [len(by_skill[key]) for key in top], "提及該技能的唯一刊登（筆）",
               annotations=[f"{len(by_skill[k])} 筆 · {len(by_skill[k]) / count:.1%}" for k in top])
    selected = ranked[:8]
    id_sets = [{job["vacancy_id"] for job in jobs} for jobs in groups.values()]
    table = [[len(ids & by_skill[skill]) for skill in selected] for ids in id_sets]
    fig, ax = figure("職務 × 技能提及矩陣", f"全市場前 {len(selected)} 項技能；格內為唯一刊登數（全部 n={count}）。",
                     width=12.2, height=6.1)
    heat = ax.imshow(table, cmap="Purples", aspect="auto", vmin=0)
    highest = max(map(max, table))
    for row, values in enumerate(table):
        for col, value in enumerate(values):
            ax.text(col, row, value, ha="center", va="center", color="white" if value > highest * 0.53 else INK)
    ax.set(xticks=range(len(selected)), xticklabels=[dictionary[key] for key in selected],
           yticks=range(len(groups)), yticklabels=[f"{name}（n={len(jobs)}）" for name, jobs in groups.items()])
    ax.tick_params(axis="both", length=0)
    fig.colorbar(heat, ax=ax, label="唯一刊登（筆）", shrink=0.79, ticks=MaxNLocator(integer=True))
    save(fig, output, "08-role-skill-matrix")

    recognized = set().union(*by_skill.values())
    matches = [len(ids & recognized) for ids in id_sets]
    coverage = [count / len(ids) for count, ids in zip(matches, id_sets)]
    horizontal(output, "09-skill-coverage", "各職務的技能辨識覆蓋率",
               f"全快照辨識到技能 {len(recognized)}/{count} 筆；各列分母為該職務刊登。",
               list(groups), coverage, "辨識到任一技能的刊登占比", percent=True,
               annotations=[f"{n}/{len(ids)} · {p:.1%}" for n, ids, p in zip(matches, id_sets, coverage)])
    return by_skill


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, help="Traditional Chinese font file when font auto-detection is unavailable")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/figures")
    args = parser.parse_args()
    configure_font(args.font)
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = rows(OUTPUT / "vacancies_market.csv")
    links = rows(OUTPUT / "vacancy_skills.csv")
    skills = rows(OUTPUT / "skill_dictionary.csv")
    dictionary = {row["skill_id"]: row["skill_name"] for row in skills}
    jobs_by_id = {job["vacancy_id"]: job for job in jobs}
    pairs = {(row["vacancy_id"], row["skill_id"]) for row in links}
    if (len(jobs_by_id) != len(jobs) or len(dictionary) != len(skills) or len(pairs) != len(links)
            or any(job not in jobs_by_id or skill not in dictionary for job, skill in pairs)):
        raise ValueError("Published CSVs contain duplicate keys or invalid bridge references")
    _, raw = read_snapshot(ROOT / "data/raw" / SNAPSHOT)
    valid = [job for job in jobs if monthly(job)]
    roles = Counter(job["occupation_group"] for job in jobs)
    cities = Counter(job["city"] or "未知" for job in jobs)
    city_rank = sorted(cities.items(), key=lambda item: (-item[1], item[0]))
    cutoff = city_rank[min(10, len(city_rank)) - 1][1]
    groups = {name: [job for job in jobs if job["occupation_group"] == name] for name, _ in roles.most_common()}
    count = len(jobs)
    for filename, title, values in (
        ("01-role-demand", "資訊職務刊登需求", roles.most_common()),
        ("02-county-demand", "縣市刊登需求前十名（含並列）", [(name, n) for name, n in city_rank if n >= cutoff]),
    ):
        labels, counts = zip(*values)
        horizontal(args.output, filename, title, f"比較分母為全快照 {count} 筆唯一刊登。",
                   labels, counts, "唯一刊登（筆）", annotations=[f"{n} 筆 · {n/count:.1%}" for n in counts])
    plot_scatter(args.output, groups, count)
    plot_salary(args.output, jobs, valid)
    plot_qualifications(args.output, groups, count)
    by_skill = plot_skills(args.output, groups, jobs_by_id, dictionary, links)

    entry = [job for job in jobs if job["experience_min_months"] == "0"]
    entry_roles = Counter(job["occupation_group"] for job in entry)
    labels, counts = zip(*entry_roles.most_common())
    horizontal(args.output, "10-entry-exploration", "無最低經驗要求的職缺分布",
               f"最低經驗明確為 0 個月 n={len(entry)}；含各學歷與地區。",
               labels, counts, "無最低經驗要求的唯一刊登（筆）",
               annotations=[f"{n} 筆 · {n/len(entry):.1%}" for n in counts])
    employers = {parse_qs(urlsplit(job["source_job_url"]).query)["EMPLOYER_ID"][0] for job in jobs}
    audit = {
        "raw_rows": len(raw), "raw_unique": len({stable_key(row) for row, _, _ in raw}),
        "postings": count, "employers": len(employers), "openings": sum(int(job["openings"]) for job in jobs),
        "median_monthly": median(map(midpoint, valid)), "salary": Counter(map(salary_status, jobs)),
        "salary_bins": Counter(int(midpoint(job) // 10000) for job in valid),
        "known_experience": sum(bool(job["experience_min_months"]) for job in jobs), "zero_experience": len(entry),
        "education": Counter(job["education"] for job in jobs), "skills": len(dictionary), "pairs": len(pairs),
        "recognized": len({job for job, _ in pairs}), "requirements": Counter(row["requirement"] for row in links),
        "sql": len(by_skill["sql"]), "sql_or_python": len(by_skill["sql"] | by_skill["python"]),
        "sql_and_python": len(by_skill["sql"] & by_skill["python"]), "roles": roles, "cities": cities,
        "entry_roles": entry_roles, "entry_monthly": sum(monthly(job) for job in entry),
    }
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
