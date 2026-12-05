# Career Compass 職涯羅盤 — Power BI 星形模型

## 開啟與重新整理

開啟 [CareerCompass.pbip](../CareerCompass.pbip)。工作區原始報表是 `CareerCompass.pbix`，其中的空白報表頁及主題已帶入新的 PBIP。原 PBIX 保留。模型使用 TMDL，原始定義位於 `CareerCompass.SemanticModel/definition/`。目前包含三頁原生互動報表，詳見 [dashboard.md](dashboard.md)。

Power Query 的 `DataFolder` 參數指向 `D:\CareerCompass\data\processed\20261204-235434-skills-reviewed`。搬移專案時，在 Power Query 更新此參數後重新整理。查詢共用 `ReadCsv` 讀取 UTF-8 CSV；`JobStage` 設定型別及組合鍵。職業代碼與來源識別碼維持文字，日期、招募名額及薪資依用途轉型。三個來源是 `vacancies_market.csv`、`skill_dictionary.csv` 及 `vacancy_skills.csv`，詳見 [DataSource.md](DataSource.md) 與 [DataCleaning.md](DataCleaning.md)。

## 資料表與資料粒度

| 表 | 一列代表 | 主鍵或唯一性 |
| --- | --- | --- |
| fct職缺明細 | 一筆唯一公開職缺刊登 | `vacancy_id` |
| dim職務分類 | 官方職業代碼、名稱、職務大類、細分類及分類狀態的組合 | `occupation_key`。同一官方職類可對應不同職務大類。 |
| dim公司資料 | 一個可識別的刊登雇主 | `company_key`。優先用官方雇主 ID，備援使用正規化公司名稱。同名可能合併，備援方式可在維度查看。 |
| dim地區資料 | 一組縣市與行政區 | `geography_key`。行政區未知仍可按縣市分析。 |
| dim求職條件 | 一組學歷、經驗狀態、最低經驗月數及職務性質 | `qualification_key`。零個月表示明示無最低經驗要求，空白表示無法判定月數。 |
| dim日期 | 一個連續的日曆日期 | `日期`。DAX 採有效更新日與截止日的聯集上下界。 |
| dim技能資料 | 一個標準化技能 | `skill_id` |
| bridge職缺技能 | 一筆刊登與一項技能的組合 | `vacancy_id` + `skill_id`。保留必要、加分及來源證據。 |

日曆包含年份、季別、月份、星期及年月。星期依星期一至星期日排序，年月依年月序排序。實際資料邊界為 2022-05-10 至 2035-12-31，包含遠期截止日，合計 4,984 天。此區間只代表日期欄位的上下界。擷取快照日期為 2026-12-04。

## 關聯與篩選

下表的箭頭是單向篩選方向。每條為一對多。

| 一端 | 多端 | 狀態 |
| --- | --- | --- |
| dim職務分類.occupation_key | fct職缺明細.occupation_key | 作用中 |
| dim公司資料.company_key | fct職缺明細.company_key | 作用中 |
| dim地區資料.geography_key | fct職缺明細.geography_key | 作用中 |
| dim求職條件.qualification_key | fct職缺明細.qualification_key | 作用中 |
| dim日期.日期 | fct職缺明細.updated_date | 作用中，日期切片器預設使用職缺更新日 |
| dim日期.日期 | fct職缺明細.deadline_date | 非作用中，截止日分析的量值可用 `USERELATIONSHIP` 啟用 |
| fct職缺明細.vacancy_id | bridge職缺技能.vacancy_id | 作用中 |
| dim技能資料.skill_id | bridge職缺技能.skill_id | 作用中 |

地區、職務、日期等條件先篩選事實表，再傳到技能對應表。技能切片器直接篩選技能對應表。多選技能採任一技能符合的口徑，同一職缺在分子只計一次。一般職缺總數不隨技能切片器變化，因此可作為技能提及率的分母。如後續視覺需要以技能篩選薪資，可使用 `TREATAS(VALUES('bridge職缺技能'[vacancy_id]), 'fct職缺明細'[vacancy_id])` 明確將職缺集合傳回事實表。

## DAX 量值定義

可執行的完整定義位於 [fct職缺明細.tmdl](../CareerCompass.SemanticModel/definition/tables/fct職缺明細.tmdl)。

| 量值 | DAX 計算口徑 |
| --- | --- |
| 不重複職缺刊登數 | `DISTINCTCOUNT` 事實表的 `vacancy_id`。 |
| 刊登企業數 | `DISTINCTCOUNTNOBLANK` 事實表的 `company_key`。 |
| 招募需求人數 | `SUM` 事實表的 `openings`，忽略空白。 |
| 有效月薪樣本數 | 在月薪且 `salary_comparable = 1` 的篩選下，計算唯一職缺數。 |
| 刊登月薪區間中點中位數 | 對相同有效月薪樣本的 `salary_midpoint_estimate` 取 `MEDIAN`。中點為估計值。 |
| 無最低經驗要求比例 | 最低月數為 0 且非空白的職缺數，除以最低月數非空白的職缺數。 |
| 各職務大類職缺占比 | 目前職缺數除以移除職務大類及細分類篩選後的職缺數，保留其他篩選。 |
| 技能提及職缺數 | `DISTINCTCOUNT` 技能對應表的 `vacancy_id`。沒有技能篩選時是有任一技能記錄的職缺數。 |
| 技能提及率 | 技能提及職缺數除以同地區、職務、日期及求職條件下的全部職缺數，包含無技能記錄的職缺。 |

## 原快照驗收基準

已在 **Power BI Desktop 開啟 PBIP、重新整理所有資料、執行 DAX 查詢並儲存**。三份 CSV 也獨立驗證過主鍵、技能複合鍵與雙端外鍵，無重複鍵或技能孤兒列。維度由事實來源共用的鍵生成；Desktop 重新整理、關聯載入及交叉篩選均成功。此快照 364 筆均能從來源網址取得官方雇主 ID。

| 檢查 | Desktop 實測 |
| --- | --- |
| 不重複職缺／刊登公司／招募名額 | 364／240／807 |
| 有效月薪／刊登月薪區間中點中位數 | 158 筆／NT$40,000 |
| 無最低經驗要求比例 | 191／363，52.62% |
| 日曆／技能字典／技能對應 | 4,984／118／400 |
| 有技能記錄的職缺／提及率 | 141／38.74% |
| 多選 Python 或 SQL | 55 條關聯，48 筆唯一刊登 |
| 臺北市 × 軟體與應用程式開發 | 25 筆，占臺北市 71 筆的 35.21% |
| 臺北軟體 × Python 或 SQL | 7 筆，提及率 28.00%（7／25） |

可在 Desktop 的 DAX 查詢檢視重跑已儲存的驗收查詢。主報表已切換到同快照的技能複核衍生資料，技能字典 126 種、關聯 460 組、辨識刊登 163 筆（44.8%）。技能橋接追加 `source_field`，技能維度追加複核新詞的 `evidence_kind`。完整比較見 [dashboard.md](dashboard.md)。
