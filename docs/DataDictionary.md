# Career Compass V1.1｜正式資料字典

Power Query 從 [正式 CSV 目錄](../data/processed/20261204-235434-skills-reviewed/) 匯入下列三張表。文字 ID 保留前導零。空白表示未知、未提供或不適用，依各欄說明判讀。模型另透過 Power Query 建立四個維度組合鍵。 [模型欄位與鍵](StarSchema.md)

## vacancies_market.csv

每列一筆唯一刊登。

| 欄位 | 中文定義 |
| --- | --- |
| vacancy_id | 刊登唯一識別碼，連接技能橋接表 |
| title | 公告職務名稱 |
| company | 刊登雇主名稱，計數優先採網址內官方雇主識別碼 |
| occupation_code | 官方通俗職業代碼，保留前導零 |
| occupation_name | 依官方對照查得的職業名稱 |
| occupation_group | 分析用職務大類，證據不足列未分類 |
| occupation_subgroup | 職務細分類，證據不足留空 |
| classification_status | 已分類、依官方職類或待確認 |
| city | 工作地點縣市 |
| district | 工作行政區，未指定或未提供時留空 |
| work_type | 工作性質，例如全職 |
| work_time | 工作時間文字，來源未填時留空 |
| job_detail | 公告工作內容，經文字正規化 |
| openings | 公告招募名額 |
| education | 公告最低學歷或不拘 |
| experience | 經驗條件判定狀態 |
| experience_min_months | 最低經驗月數，明示無要求為零，未知留空 |
| pay_method | 核薪方式 |
| salary_unit | 計薪單位，無法判定時留空 |
| salary_type | 月薪、時薪或條件核薪等清理後類型 |
| salary_terms | 來源核薪說明原文 |
| salary_min | 同計薪單位下限金額，未揭露留空 |
| salary_max | 同計薪單位上限金額，未揭露留空 |
| salary_midpoint_estimate | 可比較上下限的算術平均，以原計薪單位表示 |
| salary_comparable | 可比較旗標，1 表示單位明確且具有效上下限，月薪分析再限月薪 |
| skill_count | 此刊登的唯一技能數，零表示未辨識 |
| updated_date | 來源刊登更新日，年月日 |
| deadline_date | 指定截止日，額滿為止時留空 |
| deadline_status | 截止日狀態，例如額滿為止 |
| source_job_url | 官方刊登原文網址 |
| source_file | 正式快照中的來源 XML 檔名 |
| source_row | 該 XML 中從 1 起算的刊登列號 |

## 品質稽核輸出

| 檔案 | 粒度與用途 |
| --- | --- |
| `classification_audit.csv` | 每筆納入刊登一列，保存職稱、職類代碼、重新分類的證據與 XML 來源位置。 |
| `skill_coverage_by_role.csv` | 每個職務大類一列，包含全部刊登 `postings`、有命中的刊登 `recognized` 與覆蓋率 `coverage`。 |
| `skill_review_summary.json` | 正式快照整體總量及需求標記摘要，用於資料核對。 |

## skill_dictionary.csv

每列一個標準技能。

| 欄位 | 中文定義 |
| --- | --- |
| skill_id | 標準技能識別碼 |
| skill_name | 技能顯示名稱 |
| aliases | 同義詞與拼寫變體，以直線分隔 |
| evidence_kind | 經複核技能的證據類型，未分級時留空 |

## vacancy_skills.csv

每列一組唯一刊登與技能。

| 欄位 | 中文定義 |
| --- | --- |
| vacancy_id | 刊登唯一識別碼，連接技能橋接表 |
| skill_id | 標準技能識別碼 |
| requirement | 原文需求標記，必要、加分或未標示 |
| matched_alias | 實際命中詞，可大小寫正規化 |
| required_evidence | 必要條件的原文片段 |
| preferred_evidence | 加分條件的原文片段 |
| mention_evidence | 一般提及的原文片段 |
| source_field | 證據來源欄位，職稱或工作內容 |
| source_file | 正式快照中的來源 XML 檔名 |
| source_row | 該 XML 中從 1 起算的刊登列號 |
