# Career Compass 職涯羅盤 — Power BI 星形模型

## 開啟與重新整理

正式報表 [CareerCompass.pbip](../CareerCompass.pbip) 連接以 TMDL 定義的模型。可在 Power Query 的「管理參數」更新 `DataFolder`。預設路徑為 `D:\CareerCompass\data\processed\20261204-235434-skills-reviewed`。搬移專案後使用新位置下該目錄的完整路徑，按「關閉並套用」後重新整理。讀取函式接受目錄末尾的斜線或反斜線。

`ReadCsv` 讀取 UTF-8 的 `vacancies_market.csv`、`skill_dictionary.csv` 及 `vacancy_skills.csv`。`JobStage` 設定型別及組合鍵。職業代碼與來源識別碼維持文字，日期、招募名額及薪資依用途轉型。[資料來源](DataSource.md) · [資料清理](DataCleaning.md) · [開啟與重新整理](../README.md)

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

地區、職務、日期等條件先篩選事實表，再傳到技能對應表。V1.1 單頁版的技能選取先篩選橋接表，再透過量值內的 `CROSSFILTER` 將符合技能的刊登篩回至事實表。多選技能採任一命中，同一刊登只計一次。提及率分母用 `REMOVEFILTERS` 還原同一求職範圍的全部刊登。任職條件 Field Parameters 表獨立於模型關聯。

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

| 補充量值 | DAX 計算口徑 |
| --- | --- |
| 技能辨識職缺顯示、技能覆蓋率顯示 | 用 `REMOVEFILTERS` 清除技能維度篩選後計算橋接表的唯一刊登；分母保留求職條件。 |
| 所選技能提及摘要 | 有技能選取時使用橋接表唯一刊登數，分母是同一求職範圍的事實表刊登數。多選採集合聯集。 |
| 基準技能提及筆數 | 保留矩陣上各技能欄位的篩選。當職務有刊登且該技能未命中時顯示 0。 |
| 市場主結論 | 依當前範圍計排名及占比。單一職務大類時呈現刊登數，縣市有唯一首位才補充；多個職務並列時列出所有首位。 |
| 月薪閱讀值、月薪端點摘要 | 採相同有效月薪定義；1 至 6 筆顯示樣本不足，至少 7 筆才呈現金額。 |

## V1.0 快照核對

| 檢查 | V1.0 |
| --- | --- |
| 刊登／企業／招募名額 | 364／240／807 |
| 有效月薪／區間中點中位數 | 158／NT$40,000 |
| 無最低經驗要求比例 | 191／363（52.62%） |
| 日曆／技能字典／橋接表 | 4,984 日／128 種／462 組 |
| 技能辨識覆蓋率 | 164／364（45.1%） |
| SQL 或 Python | 55 組關聯，48 筆唯一刊登 |
| 臺北市 × 軟體與應用程式開發 | 依目前職務分類及縣市切片器重新計算 |

