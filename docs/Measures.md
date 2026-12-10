# Career Compass V1.1｜DAX 指標

本頁說明 16:9 單頁報表的計數、分母及例外狀態。全選值來自台灣就業通 2026-12-04 正式快照，以下公式對應 [事實表的 TMDL 定義](../CareerCompass.SemanticModel/definition/tables/fct職缺明細.tmdl)。使用資料表和欄位可在各公式中追溯。 [資料字典](DataDictionary.md) · [星形模型](StarSchema.md)

## KPI 與主要視覺口徑

| 指標 | 分子、分母與篩選 | 全選基準與用途 |
| --- | --- | --- |
| 唯一職缺刊登 | 事實表唯一 `vacancy_id`。計數無分母，技能選取時以橋接表命中的刊登篩回。 | **364 筆**。KPI、職務樹圖面積、縣市排行、散佈圖 X 軸、揭露及任職組成。KPI 空值轉 0。 |
| 刊登企業 | 事實表非空 `company_key` 的相異值，鍵優先採官方雇主 ID。 | **240 家**。KPI、縣市及散佈圖工具提示。KPI 空值轉 0。 |
| 招募名額 | 加總當前刊登的 `openings`，空白略過。每筆可對應多人。 | **807 人**。KPI、散佈圖氣泡大小及縣市工具提示。KPI 空值轉 0。 |
| 無最低經驗要求比例 | 最低經驗 0 個月且非空的唯一刊登 ÷ 經驗月數非空的刊登。 | **191／363（52.6%）**。KPI。分母沒有可判定樣本時留空。 |
| 有效月薪及月薪中點中位數 | 月薪且 `salary_comparable = 1` 的唯一刊登數。每筆先取公告上下限算術平均，再取中位數。 | **158 筆、NT$40,000**。KPI、散佈圖 Y 軸、縣市及散佈圖工具提示。少於 7 筆的群組不顯示中位金額，文字卡依狀況顯示「無符合職缺」、「無有效月薪」或「樣本不足」。 |
| 視覺分布與組成 | 薪資狀態和職務樹圖以當前可見刊登為比較分母。任職組成以該職務在目前條件下的全部刊登為分母。月薪分布每 NT$10,000 一組。 | 最大職務為 **122／364（33.5%）**；大學為 **199／364（54.7%）**；直方圖計 158 筆，排除無有效中點的資料。零分母留空。 |
| 月薪揭露率與有效月薪比例 | 至少有一個正數月薪端點的刊登 ÷ 全部唯一刊登；有效月薪比例則用兩端完整的可比較月薪作分子。 | **210／364（57.7%）** 與 **158／364（43.4%）**。揭露率是模型量值，單頁環形圖改按互斥狀態呈現。 |
| 技能提及率與排名 | 橋接表命中某項技能的唯一刊登 ÷ 移除技能維度篩選後、仍符合其他求職條件的全部刊登。按提及數降冪，同筆數由 `skill_id` 決定排名。 | SQL **35／364（9.6%）**；SQL 或 Python **48／364（13.2%）**。Top 10 圖與工具提示。排名超過 10 或無命中時不顯示。 |
| 技能辨識覆蓋率 | 清除技能維度篩選後，至少有一組技能關聯的唯一刊登 ÷ 同一基準市場的全部刊登。 | **164／364（45.1%）**。模型量值及[靜態覆蓋率圖](figures/09-skill-coverage.png)。有刊登卻零命中時為 0；沒有刊登時留空。 |

## 技能選取與分母

選取 SQL 時，刊登 KPI 在篩選後的職缺集合計算，對應 35 筆。技能排行的提及率刻意移除技能維度條件，保留 364 筆的基準分母。選多項技能時，橋接表唯一刊登計數對命中集合取聯集，SQL 與 Python 同時命中的 7 筆各只算一次。地區、職務、薪資等條件仍與技能集合共同限制刊登範圍。這段是 DAX 定義與 CSV 推導，最新版 Desktop 的 Ctrl 多選仍待逐項補驗。 [操作與互動矩陣](dashboard.md) · [Desktop 驗收](acceptance-v1.1.md)

## 實際 DAX 公式

下列公式按 TMDL 物件命名摘錄。格式字串、譜系及隱藏設定以 TMDL 為準。

### 刊登、企業與經驗

```dax
DEFINE
    MEASURE 'fct職缺明細'[不重複職缺刊登數] =
    IF(ISFILTERED('dim技能資料'),
        CALCULATE(DISTINCTCOUNT('fct職缺明細'[vacancy_id]), CROSSFILTER('bridge職缺技能'[vacancy_id], 'fct職缺明細'[vacancy_id], BOTH)),
        DISTINCTCOUNT('fct職缺明細'[vacancy_id]))

    MEASURE 'fct職缺明細'[刊登企業數] =
    IF(ISFILTERED('dim技能資料'),
        CALCULATE(DISTINCTCOUNTNOBLANK('fct職缺明細'[company_key]), CROSSFILTER('bridge職缺技能'[vacancy_id], 'fct職缺明細'[vacancy_id], BOTH)),
        DISTINCTCOUNTNOBLANK('fct職缺明細'[company_key]))

    MEASURE 'fct職缺明細'[招募需求人數] =
    IF(ISFILTERED('dim技能資料'),
        CALCULATE(SUM('fct職缺明細'[openings]), CROSSFILTER('bridge職缺技能'[vacancy_id], 'fct職缺明細'[vacancy_id], BOTH)),
        SUM('fct職缺明細'[openings]))

    MEASURE 'fct職缺明細'[無最低經驗要求比例] = DIVIDE(CALCULATE([不重複職缺刊登數], KEEPFILTERS('dim求職條件'[experience_min_months] = 0 && NOT ISBLANK('dim求職條件'[experience_min_months]))), CALCULATE([不重複職缺刊登數], KEEPFILTERS(NOT ISBLANK('dim求職條件'[experience_min_months]))))

    MEASURE 'fct職缺明細'[刊登數顯示為零] = COALESCE([不重複職缺刊登數], 0)

    MEASURE 'fct職缺明細'[企業數顯示為零] = COALESCE([刊登企業數], 0)

    MEASURE 'fct職缺明細'[需求人數顯示為零] = COALESCE([招募需求人數], 0)
```

### 月薪與有效樣本

```dax
DEFINE
    MEASURE 'fct職缺明細'[有效月薪樣本數] = CALCULATE([不重複職缺刊登數], KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"), KEEPFILTERS('fct職缺明細'[salary_comparable] = 1))

    MEASURE 'fct職缺明細'[薪資中點中位數] =
    IF(ISFILTERED('dim技能資料'),
        CALCULATE(MEDIAN('fct職缺明細'[salary_midpoint_estimate]), CROSSFILTER('bridge職缺技能'[vacancy_id], 'fct職缺明細'[vacancy_id], BOTH)),
        MEDIAN('fct職缺明細'[salary_midpoint_estimate]))

    MEASURE 'fct職缺明細'[刊登月薪區間中點中位數] = CALCULATE([薪資中點中位數], KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"), KEEPFILTERS('fct職缺明細'[salary_comparable] = 1))

    MEASURE 'fct職缺明細'[月薪中位估計] = IF([有效月薪樣本數] >= 7, [刊登月薪區間中點中位數])

    MEASURE 'fct職缺明細'[月薪中點中位數（比較）] = [月薪中位估計]

    MEASURE 'fct職缺明細'[月薪閱讀值] = VAR Jobs = [不重複職缺刊登數] VAR Samples = COALESCE([有效月薪樣本數], 0) RETURN SWITCH(TRUE(), ISBLANK(Jobs), "無符合職缺", Samples = 0, "無有效月薪", Samples < 7, "樣本不足", "NT$" & FORMAT([月薪中位估計], "#,0", "en-US"))

    MEASURE 'fct職缺明細'[月薪樣本顯示為零] = COALESCE([有效月薪樣本數], 0)

    MEASURE 'fct職缺明細'[月薪揭露刊登數] = CALCULATE([不重複職缺刊登數], KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"), KEEPFILTERS('fct職缺明細'[salary_min] > 0 || 'fct職缺明細'[salary_max] > 0))

    MEASURE 'fct職缺明細'[月薪揭露比例] = DIVIDE(COALESCE([月薪揭露刊登數], 0), [不重複職缺刊登數])
```

### 職務與薪資分布

```dax
DEFINE
    MEASURE 'fct職缺明細'[職務需求占比] =
    DIVIDE([不重複職缺刊登數],
        CALCULATE([不重複職缺刊登數], ALLSELECTED('dim職務分類'[occupation_group], 'dim職務分類'[細分類顯示])))

    MEASURE 'fct職缺明細'[薪資狀態占比] =
    DIVIDE([不重複職缺刊登數],
        CALCULATE([不重複職缺刊登數], ALLSELECTED('fct職缺明細'[薪資揭露狀態])))

    MEASURE 'fct職缺明細'[任職條件占比] =
    DIVIDE([不重複職缺刊登數],
        CALCULATE([不重複職缺刊登數],
            ALLSELECTED('dim求職條件'[最低學歷], 'dim求職條件'[學歷序], 'dim求職條件'[經驗區間], 'dim求職條件'[經驗區間序])))

    COLUMN 'fct職缺明細'[薪資揭露狀態] =
    SWITCH(TRUE(),
        [salary_unit] = "月薪" && [salary_comparable] = 1, "完整可比較月薪",
        [salary_unit] = "月薪" && [salary_min] > 0 && NOT ([salary_max] > 0), "僅揭露月薪下限",
        [salary_type] = "依條件核薪", "條件核薪",
        [salary_unit] = "時薪", "時薪",
        ISBLANK([salary_unit]) && ISBLANK([salary_type]) && ISBLANK([salary_terms]), "未揭露",
        "其他狀態")

    COLUMN 'fct職缺明細'[月薪分組下界] =
    IF([salary_unit] = "月薪" && [salary_comparable] = 1 && [salary_midpoint_estimate] > 0,
        INT(DIVIDE([salary_midpoint_estimate], 10000)) * 10000)

    COLUMN 'fct職缺明細'[月薪中點分組] =
    VAR LowerBound = [月薪分組下界]
    RETURN IF(NOT ISBLANK(LowerBound), FORMAT(LowerBound / 10000, "0") & "–<" & FORMAT(LowerBound / 10000 + 1, "0"))
```

### 技能排行、提及及覆蓋

```dax
DEFINE
    MEASURE 'fct職缺明細'[技能提及職缺數] = DISTINCTCOUNT('bridge職缺技能'[vacancy_id])

    MEASURE 'fct職缺明細'[技能提及率] = DIVIDE([技能提及職缺數], CALCULATE([不重複職缺刊登數], REMOVEFILTERS('dim技能資料')))

    MEASURE 'fct職缺明細'[技能刊登排名] = VAR CurrentSkill = SELECTEDVALUE('dim技能資料'[skill_id]) VAR CurrentCount = [技能提及職缺數] VAR Candidates = ALLSELECTED('dim技能資料') VAR Scored = ADDCOLUMNS(Candidates, "@Count", VAR CandidateSkill = 'dim技能資料'[skill_id] RETURN CALCULATE([技能提及職缺數], REMOVEFILTERS('dim技能資料'), 'dim技能資料'[skill_id] = CandidateSkill)) RETURN IF(NOT ISBLANK(CurrentSkill) && CurrentCount > 0, 1 + COUNTROWS(FILTER(Scored, [@Count] > CurrentCount || ([@Count] = CurrentCount && 'dim技能資料'[skill_id] < CurrentSkill))))

    MEASURE 'fct職缺明細'[技能 TOP 10] = VAR SkillRank = [技能刊登排名] RETURN IF(NOT ISBLANK(SkillRank) && SkillRank <= 10, [技能提及職缺數])

    MEASURE 'fct職缺明細'[排行技能提及率] = IF(NOT ISBLANK([技能 TOP 10]), [技能提及率])

    MEASURE 'fct職缺明細'[排行提及率分母] = IF(NOT ISBLANK([技能 TOP 10]), CALCULATE([不重複職缺刊登數], REMOVEFILTERS('dim技能資料')))

    MEASURE 'fct職缺明細'[技能辨識職缺顯示] =
    VAR Jobs = CALCULATE([不重複職缺刊登數], REMOVEFILTERS('dim技能資料'))
    VAR Matched = CALCULATE([技能提及職缺數], REMOVEFILTERS('dim技能資料'))
    RETURN IF(Jobs > 0, COALESCE(Matched, 0))

    MEASURE 'fct職缺明細'[技能覆蓋率顯示] = DIVIDE([技能辨識職缺顯示], CALCULATE([不重複職缺刊登數], REMOVEFILTERS('dim技能資料')))

    MEASURE 'fct職缺明細'[職缺技能關聯數] = COUNTROWS('bridge職缺技能')
```
