# Career Compass V1.1｜Power BI 星形模型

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
| 任職條件維度 | 一個 Field Parameter 選項 | 獨立計算表，列出最低學歷與工作經驗。16:9 首頁使用最低學歷，畫布無切換控制項。 |

日曆包含年份、季別、月份、星期及年月。星期依星期一至星期日排序，年月依年月序排序。實際資料邊界為 2022-05-10 至 2035-12-31，包含遠期截止日，合計 4,984 天。此區間只代表日期欄位的上下界。擷取快照日期為 2026-12-04。

## 關聯與篩選

模型關聯均為一對多。作用中的篩選由一端傳往多端，對應表列在圖下方。日期對截止日的虛線為非作用中關聯。Field Parameter 表獨立存在。 [實際 TMDL 關聯](../CareerCompass.SemanticModel/definition/relationships.tmdl)

```mermaid
erDiagram
    ROLE["dim職務分類"] {
        string occupation_key PK
    }
    COMPANY["dim公司資料"] {
        string company_key PK
    }
    REGION["dim地區資料"] {
        string geography_key PK
    }
    QUAL["dim求職條件"] {
        string qualification_key PK
    }
    CAL["dim日期"] {
        date 日期 PK
    }
    FACT["fct職缺明細"] {
        string vacancy_id PK
        string occupation_key FK
        string company_key FK
        string geography_key FK
        string qualification_key FK
        date updated_date FK
        date deadline_date FK
    }
    SKILL["dim技能資料"] {
        string skill_id PK
    }
    BRIDGE["bridge職缺技能"] {
        string vacancy_id FK "複合唯一鍵之一"
        string skill_id FK "複合唯一鍵之一"
        string requirement
    }
    PARAM["任職條件維度"] {
        string 任職條件維度
    }
    ROLE ||--o{ FACT : "職務・作用中"
    COMPANY ||--o{ FACT : "雇主・作用中"
    REGION ||--o{ FACT : "地區・作用中"
    QUAL ||--o{ FACT : "條件・作用中"
    CAL ||--o{ FACT : "更新日・作用中"
    CAL ||..o{ FACT : "截止日・非作用中"
    FACT ||--o{ BRIDGE : "刊登・作用中"
    SKILL ||--o{ BRIDGE : "技能・作用中"
```

| 一端 | 多端 | 狀態 |
| --- | --- | --- |
| dim職務分類.occupation_key | fct職缺明細.occupation_key | 作用中 |
| dim公司資料.company_key | fct職缺明細.company_key | 作用中 |
| dim地區資料.geography_key | fct職缺明細.geography_key | 作用中 |
| dim求職條件.qualification_key | fct職缺明細.qualification_key | 作用中 |
| dim日期.日期 | fct職缺明細.updated_date | 作用中。16:9 首頁沒有日期切片器 |
| dim日期.日期 | fct職缺明細.deadline_date | 非作用中，截止日分析的量值可用 `USERELATIONSHIP` 啟用 |
| fct職缺明細.vacancy_id | bridge職缺技能.vacancy_id | 作用中 |
| dim技能資料.skill_id | bridge職缺技能.skill_id | 作用中 |

地區、職務、日期等條件先篩選事實表，再傳到技能對應表。V1.1 單頁版的技能選取先篩選橋接表，再透過量值內的 `CROSSFILTER` 將符合技能的刊登篩回至事實表。多選技能採任一命中，同一刊登只計一次。提及率分母用 `REMOVEFILTERS` 還原同一求職範圍的全部刊登。任職條件 Field Parameters 表獨立於模型關聯。

計算公式、分母及全選基準集中在 [DAX 指標](Measures.md)，原始檔位於 [語意模型定義](../CareerCompass.SemanticModel/definition/)。

