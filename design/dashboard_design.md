# Career Compass 職涯羅盤｜Power BI 儀表板設計

## V1.0 實作

| 頁面 | 版面與閱讀重點 |
| --- | --- |
| 就業市場總覽 | 四張 KPI 下方設一列動態市場摘要。職務需求及地區圖同列，學歷與經驗分析置於下方。 |
| 薪資與任職條件 | 主視覺比較各職務、經驗組的刊登月薪區間中點中位數與有效樣本數。逐筆明細及原文連結占底部主要寬度。下限和上限中位數與學歷矩陣置於底部次要區域。 |
| 人才技能洞察 | 技能 TOP 10 置左並放大，右側保留全市場基準技能矩陣及職務覆蓋率表。覆蓋率與所選技能提及率各有獨立 KPI。技能類型分布退出主畫面，原文標記摘要保留。 |

三頁採 1600 × 900 紫色畫布，內容左緣 x=36，右側同步切片器 x=1280，頁尾自 y=828 起。採用原有色彩、圓角與字型。指標定義、實際畫面與操作見 [V1.0 正式報表](../README.md) 和 [閱讀指南](../docs/dashboard.md)。

## 歷史設計原型

以下 PNG 是既有設計原型，採複核前資料與版面。

資訊科技人才需求與就業市場分析 · 1600 × 900 px · 三頁全選狀態原型

| 頁面 | 主要分析問題 | 高保真設計 |
| --- | --- | --- |
| 就業市場總覽 | 這次快照的公開刊登集中在哪些職務與縣市？ | [01-market-overview.png](01-market-overview.png) |
| 薪資與任職條件 | 有效揭露的月薪區間與最低任職條件如何分布？ | [02-careers-and-salary.png](02-careers-and-salary.png) |
| 人才技能洞察 | 公開刊登提及哪些技能，原文如何標記需求？ | [03-skill-intelligence.png](03-skill-intelligence.png) |

## 1. 資料與版面

- **指定快照**　2026-12-04，台灣時間 23:54:34 至 23:58:46，來源為台灣就業通公開職缺。依原型當時的 Power Query `DataFolder` 使用 [20261204-235434](../data/processed/20261204-235434/) 的 `vacancies_market.csv`、`vacancy_skills.csv` 與 `skill_dictionary.csv`。粒度與關聯見 [StarSchema.md](../docs/StarSchema.md)，涵蓋範圍與清理規則見 [DataSource.md](../docs/DataSource.md) 及 [DataCleaning.md](../docs/DataCleaning.md)。
- **資料限制**　整體 364 筆為單次、單平台的資訊相關公開刊登快照。頁首日期是採集日期。刊登更新日期用於明細排序；日曆表的有效上下界包含截止日，不用來推估歷年職缺。縣市用長條圖呈現，後續只有在原生地圖的租戶權限和台灣縣市定位通過驗證後，才考慮加入地圖。
- **參考構圖**　沿用附件的橫向 KPI、兩欄圖表矩陣、右側篩選區及清楚分隔的資訊層級。以原生 Power BI 卡片、長條圖、直條圖、矩陣、表格、切片器及按鈕作為建置基礎。底部保留三頁導覽、來源與各頁限制。
- **設計規格**　畫布 1600 × 900，左右邊距 36 px。頁首使用 x=36 的品牌與頁名、x=1564 右對齊更新日期。KPI 區 x=36、y=130、寬 1228、高 104，卡間距 12。主圖兩欄 x=36／656、各寬 608，上列 y=250；總覽及薪資頁下列 y=540，技能頁下列 y=568。篩選區 x=1280、y=130、寬 284、高 682。頁尾自 y=828 起。
- **字體與色彩**　中文 Microsoft JhengHei，英文與數字 Segoe UI；頁名 36 px、圖名 19 px、KPI 主值 31 px、正文與標籤約 12–15 px。主色 `#6354A5`、輔色 `#A99BD4`、淺圖表 `#DDD6ED`、頁底 `#F5F4FA`、卡片 `#FFFFFF`、主文字 `#2D2643`，卡片使用細邊界與一致圓角。熱力矩陣保留格內數字，零值用淺底。

## 2. 指標與視覺欄位

下列 `[量值]` 呼叫現有 TMDL 量值，標示「新增」者是下一階段的建置定義。PNG 中的職務簡稱僅用於較密的矩陣，正式切片器與工具提示應顯示欄位全名。

| 頁面 | KPI 及全選值 | 模型對應 |
| --- | --- | --- |
| 總覽 | 職缺刊登數 **364**；招募企業數 **240**；招募需求人數 **807** | `[不重複職缺刊登數]`、`[刊登企業數]`、`[招募需求人數]` |
| 總覽、薪資 | 月薪中位估計 **NT$40,000**；經驗不拘比例 **52.6%**（191／363） | `[刊登月薪區間中點中位數]`、`[無最低經驗要求比例]`。經驗分母排除最低月數空白 |
| 總覽 | 月薪揭露比例 **57.7%**（210／364） | 新增 `[月薪揭露刊登數]` ÷ `[不重複職缺刊登數]` |
| 薪資 | 有效月薪樣本數 **158**；主要學歷要求 **大學**（199／364，54.7%） | `[有效月薪樣本數]`；依 `dim求職條件[education]` 計唯一刊登並取最高（新增） |
| 技能 | 技能種類數 **71**；技能辨識職缺數 **141**；職缺技能關聯數 **400**；技能辨識覆蓋率 **38.7%**（141／364） | `[辨識到的技能數]`、`[技能提及職缺數]`、新增 `[職缺技能關聯數]`、`[技能提及率]`。種類數只計入當前範圍的實際命中；字典共有 118 種 |

### 就業市場總覽

| 位置與原生視覺 | 用途與欄位 | 量值、排序與提示 |
| --- | --- | --- |
| 左上／水平長條 | 職務職缺分布，軸為 `dim職務分類[occupation_group]` → `[occupation_subgroup]` | `[不重複職缺刊登數]`，依刊登數降冪；大類提示另附 `[各職務大類職缺占比]`。保留「未分類職務」，空白細分類顯示「未細分」 |
| 右上／水平長條 | 地區職缺分布，軸為 `dim地區資料[city]` | `[不重複職缺刊登數]`，依刊登數降冪，並列縣市依名稱排序。初始視窗約 8 個，捲動查看全部 19 個有刊登縣市 |
| 左下／矩陣 | 最低學歷 × 工作經驗。列為 `dim求職條件[education]`，欄為 `[經驗區間]` | `[不重複職缺刊登數]`；經驗依 `[經驗區間序]` 排序，學歷按原型順序；可見交叉組合無刊登顯示 0 |
| 右下／水平長條 | 熱門技能，軸為 `dim技能資料[skill_name]` | `[技能提及職缺數]` 前 8 名；工具提示附 `[技能提及率]`。同值以 `skill_id` 升冪取定名額 |

### 薪資與任職條件

| 位置與原生視覺 | 用途與欄位 | 量值、排序與提示 |
| --- | --- | --- |
| 左上／矩陣 | 各職務月薪區間比較。列為 `dim職務分類[occupation_group]` | 依所有刊登數降冪排列，顯示有效月薪 n、刊登下限的中位數、刊登區間中點的中位數、刊登上限的中位數。每種統計分別取中位數，單位 NT$／月 |
| 右上／直條圖 | 月薪與工作經驗，軸為 `dim求職條件[經驗區間]` | 柱高是中點中位數，提示附 `[有效月薪樣本數]`。原型類別下直接列出 n；原生實作若無法將 n 與類別一起排版，使用同序的單列矩陣列出 n，兩者共享篩選 |
| 左下／矩陣 | 職務類別 × 最低學歷。列為 `dim職務分類[occupation_group]`，欄為 `dim求職條件[education]` | `[不重複職缺刊登數]`。涵蓋篩選範圍的全部刊登，包含未揭露薪資者 |
| 右下／表格 | 有效月薪刊登的薪資及任職條件，保留一列一刊登 | `fct職缺明細[vacancy_id]`、`[title]`、`[salary_min]`、`[salary_max]`、`[updated_date]`、`[source_job_url]`；`dim地區資料[city]`；`dim求職條件[education]`、`[experience_min_months]`。設 `salary_unit = 月薪` 且 `salary_comparable = 1`。更新日降冪，同日以刊登 ID 升冪；原型預覽 8 筆。ID 用於保持粒度，正式表格可用窄欄顯示，原文連結放文字或連結欄 |

**薪資判讀**　月薪揭露只需至少一個正數端點。有效月薪則依 `salary_comparable = 1` 且 `salary_unit = "月薪"`，共 158 筆。比較圖以 n≥7 才顯示金額；n<7 時顯示樣本數及破折號，包含 n=0。整頁 KPI 仍提供當前篩選的中點中位數及其樣本數，若縮至 n<7，同步套用警示或隱藏金額，設計採隱藏金額及保留 n。所有金額皆為刊登區間統計，無法得知實付薪資。未分類職務的金額只描述該批刊登，需保留「未分類」標籤。本原型重算得到該組有效月薪 14 筆，[DataCleaning.md](../docs/DataCleaning.md) 的職務分類表列 13；V1.0 文件已校正為實際 CSV 的 14。

### 人才技能洞察

| 位置與原生視覺 | 用途與欄位 | 量值、排序與提示 |
| --- | --- | --- |
| 左上／水平長條 | 人才技能需求 TOP 10，軸為 `dim技能資料[skill_name]` | `[技能提及職缺數]` 降冪，再以 `skill_id` 升冪，顯示前 10 個正值；工具提示附 `[技能提及率]` |
| 右上／矩陣 | 職務類別 × 技能需求。列為 `dim職務分類[occupation_group]`，欄為 `dim技能資料[skill_name]` | `[技能提及職缺數]`。欄位固定為此快照全體前六名 SQL、C#、API、Linux、Python、.NET，保留順序便於比較；其他技能可在排行探索 |
| 左下／水平長條 | 技能類型分布，軸為原型技能分組 | `[職缺技能關聯數]` 降冪。分組依附錄使用原生欄位分組；原型列出有命中類型，設計與使用者研究本期 0 筆 |
| 右下／水平長條 | 技能要求標記，軸為 `bridge職缺技能[requirement]` | `[職缺技能關聯數]`。未標示 360、加分 37、必要 3。未標示代表原文沒有足夠分級證據 |
| 右下註記 | 個人技能適配與建議補強 | 延伸功能。待取得個人自填技能、同義詞對應與比對規則後，可依目標職務列出已具備及待補強技能 |

技能辨識只涵蓋文字與字典可辨識的技能。每筆刊登可提及多項技能，因此不同技能的唯一刊登數不能相加當成全體刊登數。技能類型使用關聯數，單一刊登可在多類各有關聯。

## 3. 後續新增量值與顯示規則

現有量值與欄位定義以 [TMDL](../CareerCompass.SemanticModel/definition/tables/) 為準。下列 DAX 是設計規格，尚未寫入報表或模型。

```dax
月薪揭露刊登數 =
CALCULATE(
    [不重複職缺刊登數],
    KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"),
    KEEPFILTERS(
        'fct職缺明細'[salary_min] > 0 ||
        'fct職缺明細'[salary_max] > 0
    )
)

月薪揭露比例 = DIVIDE([月薪揭露刊登數], [不重複職缺刊登數])

職缺技能關聯數 = COUNTROWS('bridge職缺技能')

月薪下限中位數 =
IF(
    [有效月薪樣本數] >= 7,
    CALCULATE(
        MEDIAN('fct職缺明細'[salary_min]),
        KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"),
        KEEPFILTERS('fct職缺明細'[salary_comparable] = 1)
    )
)

月薪中點中位數顯示 =
IF([有效月薪樣本數] >= 7, [刊登月薪區間中點中位數])

月薪上限中位數 =
IF(
    [有效月薪樣本數] >= 7,
    CALCULATE(
        MEDIAN('fct職缺明細'[salary_max]),
        KEEPFILTERS('fct職缺明細'[salary_unit] = "月薪"),
        KEEPFILTERS('fct職缺明細'[salary_comparable] = 1)
    )
)
```

現有 `[月薪比較中位數]` 有額外排除「未分類職務」的條件；本原型以新顯示量值一致套用 n≥7。各經驗與職務群組的 n 使用 `COALESCE([有效月薪樣本數], 0)`，金額維持數值量值及空白，表格可將空白視覺化成破折號。

主要學歷計算在當前篩選下建立可見的 `education` 候選，以唯一刊登數降冪取眾數；並列以教育序（碩士、大學、專科、高中、高職、不拘）再按名稱升冪，工具提示說明並列。空白學歷與零刊登類別不參與眾數；KPI 副標的占比以當前全部刊登數為分母。整頁沒有資料時顯示「無符合條件的職缺」，比例留白，矩陣只對保留的列欄顯示零值。

技能排行的精確名額可用兩個視覺篩選量值，採 `ALLSELECTED('dim技能資料')` 建立候選、在各候選 `skill_id` 下重算 `[技能提及職缺數]`（移除視覺目前技能列的過濾後套回候選 ID）、排除零值，最後以 `TOPN(8 或 10, 候選, 職缺數, DESC, skill_id, ASC)` 檢查當前技能是否入榜；保留職務及地區等外部條件。版面中的條形標色與矩陣以原生色階、資料標籤和條件格式表達。

## 4. 切片器、鑽研及導覽

| 右側切片器 | 綁定與預設 |
| --- | --- |
| 工作地區 | `dim地區資料[city]`；下拉、可搜尋、多選；預設全部 |
| 職務大類 | `dim職務分類[occupation_group]`；可多選，預設全部 |
| 職務細分類 | `dim職務分類[occupation_subgroup]`；接收大類過濾。空白可於顯示層標為「未細分」；仍以原唯一職缺鍵計數 |
| 學歷 | `dim求職條件[education]`；依最低要求選擇，含原始「不拘」 |
| 工作經驗 | `dim求職條件[經驗區間]`；依 `[經驗區間序]` 排序，含「未判定」 |
| 核薪方式 | 清理 CSV 有 `pay_method`，現有 TMDL 事實表尚未投影該欄位。本快照可由現有 `salary_type` 無損轉換：月薪、時薪 → 定期或計件；依條件核薪 → 依學經歷或證照核薪。正式實作優先從現成 `JobStage` 投影 `pay_method` 一欄，以支援未來來源的新值 |

- **切片器同步**　每個切片器在 Sync slicers 對三頁均設 Visible 與 Sync。大類對細分類設「篩選」，細分類對大類設「無」，避免回頭縮減父層選單。若變更父類後舊細類仍保留，無結果狀態提示清除細分類。
- **鑽研**　總覽職務長條依序放入大類、細分類。向下鑽研查看所點大類的子類，向上返回；階層層級與一般點選跨圖篩選是獨立操作。切片器保留兩個分開控制項。
- **一般交叉篩選**　頁一的職務、地區與條件矩陣，頁二的職務薪資、經驗圖與學歷矩陣，都在同頁對 KPI 和相容資料視覺採「篩選」。明細及總覽頁的技能排行用於接受篩選或查閱。跨頁只同步切片器，圖表點選保持頁內。
- **技能交叉篩選**　技能名稱、大類、技能類型與證據標記在第三頁用可傳遞的維度或橋接欄位過濾相容視覺。保留 `職缺事實 → 橋接`、`技能維度 → 橋接` 的單向關聯。技能或類型選取時，技能 KPI 與同頁技能視覺更新，技能提及率的全部職缺分母保留；技能類別多選採任一符合，分子按刊登去重。由橋接表 `requirement` 發出的選取仍限制技能分子。薪資及一般職缺量值維持原本維度篩選，將來若需把技能選擇傳回薪資，再以該用途的量值用 `TREATAS` 回傳職缺集合。
- **清除及導覽**　「清除篩選」採原生 Clear all slicers，清除當頁的六組切片器，透過同步群組回到三頁全部。圖表選取可再次點選同一資料點或點空白解除。下方三頁採 Page Navigator，當前頁填紫底，保留切片器選取。編輯模式可用 Ctrl＋點擊測試導覽。
- **建置參考**　[切片器與同步](https://learn.microsoft.com/power-bi/visuals/power-bi-visualization-slicers)、[清除切片器](https://learn.microsoft.com/power-bi/create-reports/buttons-apply-all-clear-all-slicers)、[交叉篩選](https://learn.microsoft.com/power-bi/explore-reports/end-user-interactions)。

## 5. 相容性與驗證

- 由正式三份 CSV 獨立重算 KPI、薪資摘要、經驗分組、矩陣交叉格與技能排行。364 個刊登鍵、118 個技能鍵均唯一；400 個刊登／技能複合鍵均唯一，橋接兩端皆有對應。
- 依現有 TMDL 核對欄位與單向關聯。下階段只須新增顯示量值、使用已存在的清理欄位 `pay_method`，並用技能維度原生欄位群組呈現類型；星形模型的資料表、主外鍵及關聯拓撲維持原設計。
- 數值驗證情境為「臺北市 × 軟體與應用程式開發」25 筆，當中提及 Python 或 SQL 共 7 筆（28.0%）；全域 Python 或 SQL 共 48 筆。另以「軟體與應用程式開發 × 無最低經驗」核對 62 筆、23 筆有效月薪、27 筆有技能記錄。
- PNG 是全選狀態的設計稿。按鈕、鑽研、書籤及原生視覺互動依本規格於正式建置後驗收。本階段未寫入 PBIP、PBIX、語意模型或原始資料。

## 附錄｜技能類型分組

分組是原型的分析維度。每個字典技能只落在一組；使用下表 ID 找出唯一的 `dim技能資料[skill_name]`，在 Power BI 對名稱建立原生欄位群組。保留技能 ID 及原始名稱，新字典值先放到待分類群組。類型以職缺技能關聯數計數。

| 類型 | 本期關聯數 | 包含的 `skill_id` |
| --- | ---: | --- |
| 程式開發與測試 | 209 | `python java kotlin react react_native javascript typescript html css angular vue nodejs php laravel csharp cpp dotnet spring spring_boot rest_api api android ios swift flutter selenium playwright powerbuilder rwd go rust ruby scala perl objective_c django flask fastapi express nextjs nestjs nuxt tailwind jquery` |
| 資料工程與分析 | 80 | `sql power_bi mysql postgresql sql_server mongodb redis opensearch oracle_db pandas numpy excel etl sqlite mariadb elasticsearch snowflake bigquery spark airflow kafka tableau looker_studio spss sas data_viz data_warehouse` |
| 雲端與系統維運 | 54 | `aws gcp azure git github gitlab docker kubernetes linux ci_cd bash terraform jenkins github_actions gke aws_ec2 aws_s3 aws_lambda` |
| 工控與硬體 | 22 | `fpga plc scada` |
| 人工智慧與機器學習 | 18 | `llm rag machine_learning deep_learning nlp pytorch tensorflow scikit_learn opencv langchain hugging_face prompt_engineering mlops computer_vision` |
| 專案與協作 | 17 | `agile scrum jira confluence pmp project_management` |
| 設計與使用者研究 | 0 | `figma adobe_xd sketch_app user_research usability_testing wireframe` |
