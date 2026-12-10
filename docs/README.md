# Career Compass V1.1 文件導覽

專案分析 2026-12-04 台灣就業通的資訊相關職缺快照。V1.1 的發佈基準是 GitHub `main` 的 `adfe3f6`。遠端 `codex/career-compass-v1.1` 當時仍指向三頁版 `534d74c`。文件以發佈版的 PBIR 及 TMDL 為準。

| 讀者 | 閱讀順序 |
| --- | --- |
| 組員、求職者、職涯導師 | [專案入口](../README.md) → [分析成果](AnalysisInsights.md) → [報表操作](dashboard.md) |
| 課程教師 | [資料來源](DataSource.md) → [ETL 與品質](DataCleaning.md) → [星形模型](StarSchema.md) → [DAX 指標](Measures.md) → [驗收](acceptance-v1.1.md) |
| 教授、面試官 | [分析成果與研究限制](AnalysisInsights.md) → [模型及篩選設計](StarSchema.md) → [版本決策](changelog.md) |
| 開發者 | [快速開始](../README.md#快速開始) → [資料字典](DataDictionary.md) → [產圖方式](AnalysisInsights.md#重製分析圖) → [驗收](acceptance-v1.1.md) |

## 專案檔案

| 位置 | 用途 |
| --- | --- |
| [CareerCompass.pbip](../CareerCompass.pbip) | V1.1 Power BI Desktop 專案入口 |
| [PBIR 定義](../CareerCompass.Report/definition/) | 單頁版面、欄位投影、書籤及視覺互動 |
| [TMDL 定義](../CareerCompass.SemanticModel/definition/) | M 查詢、表、關聯、DAX 量值與計算欄 |
| [scripts](../scripts/) | 快照蒐集、離線 ETL 與可重現圖表 |
| [data/raw](../data/raw/) · [data/rules](../data/rules/) · [data/processed](../data/processed/) | 原始 XML、複核規則與正式 CSV |
| [figures](figures/) · [screenshots](screenshots/) | CSV 靜態分析圖與歷史 Desktop 實際截圖 |

## 歷史版本

| 版本 | 檔案與紀錄 |
| --- | --- |
| V1.0 穩定版 `30d1d69` | [可直接開啟的 PBIX](../CareerCompass-V1.0.pbix) · [分析工作簿](../CareerCompass_AnalysisData.xlsx) · [歷史驗收](acceptance.md) · [市場總覽](screenshots/01-market-overview.png) · [薪資與條件](screenshots/02-salary-and-qualifications.png) · [技能](screenshots/03-skill-intelligence.png) |
| V1.1 三頁開發版 `534d74c` | [市場總覽](screenshots/v1.1/01-market-overview.png) · [薪資與條件](screenshots/v1.1/02-salary-and-qualifications.png) · [技能](screenshots/v1.1/03-skill-intelligence.png) |
| V1.1 單頁中間版與最新 16:9 版 | [驗收紀錄](acceptance-v1.1.md)分開標示兩版的 Desktop 驗證範圍。 |

原始資料、歷史文件及圖片沿用現有路徑。 [修改紀錄](changelog.md)
