# Career Compass 職涯羅盤

Career Compass 是一份 Power BI 求職市場分析報表，供資訊相關求職者、導師和職涯顧問比較公開刊登的職務、地區、薪資與技能提及情況。V1.0 與 V1.1 皆採用 2026-12-04 的單次快照。

## 版本與入口

- **V1.1 開發版**在 `codex/career-compass-v1.1` 分支開啟 [CareerCompass.pbip](CareerCompass.pbip)。三頁採用淡紫主題，新增職務 × 縣市矩陣、月薪揭露環形圖與依選取職務更新的技能矩陣。[報表操作指南](docs/dashboard.md) · [修改紀錄](docs/changelog.md) · [V1.1 驗收清單](docs/acceptance-v1.1.md)
- **V1.0 穩定版**保留於 `report/skills-reviewed` 的 `30d1d69`，可直接開啟單檔。[CareerCompass-V1.0.pbix](CareerCompass-V1.0.pbix) · [V1.0 驗收](docs/acceptance.md)

## 目前快照的五項觀察

| 觀察 | 數據 |
| --- | --- |
| 軟體與應用程式開發刊登最多 | 122／364 筆，占 33.5%。臺北市有 25 筆，為該職務大類最多的縣市。 |
| 臺北市的刊登數居首 | 71 筆，占全部刊登 19.5%；次為新竹市 47 筆。 |
| 完整月薪區間涵蓋不到一半刊登 | 210 筆揭露至少一個月薪端點，158 筆可比較，占全部刊登 43.4%；可比較樣本的區間中點中位數為 NT$40,000。 |
| SQL 是全選範圍提及最多的技能 | 35 筆提及 SQL（9.6%）；164 筆至少辨識到一項技能（45.1%），皆以 364 筆為分母。 |
| 資安與網路管理有自己的技能排行 | 77 筆刊登中，ISO 27001 有 8 筆（10.4%），Windows Server 有 7 筆（9.1%）。 |

## V1.1 三頁 Power BI Desktop 實圖

### 01 就業市場總覽

![就業市場總覽的 Power BI Desktop 畫面](docs/screenshots/v1.1/01-market-overview.png)

### 02 薪資與任職條件

![薪資與任職條件的 Power BI Desktop 畫面](docs/screenshots/v1.1/02-salary-and-qualifications.png)

### 03 人才技能洞察

![人才技能洞察的 Power BI Desktop 畫面](docs/screenshots/v1.1/03-skill-intelligence.png)

V1.0 實圖保留在原目錄。[市場總覽](docs/screenshots/01-market-overview.png) · [薪資與任職條件](docs/screenshots/02-salary-and-qualifications.png) · [人才技能洞察](docs/screenshots/03-skill-intelligence.png)

## 資料與技術架構

台灣就業通公開職缺 API 於臺灣時間 2026-12-04 23:54:34 至 23:58:46，以 22 個縣市代碼和 5 組職類條件查詢 110 批，保留 501 列原始 XML 回應。依資訊職務相關性保留 364 筆唯一刊登，合計 240 家企業和 807 個招募名額。[資料來源與查詢範圍](docs/DataSource.md)

在專案根目錄使用 Python 3.10 以上執行 `python -B scripts/run_pipeline.py`，預設讀取正式 XML、套用分類及技能複核規則，驗證後重新匯出分析 CSV。

Power Query 讀取三份 UTF-8 CSV。星形模型以唯一職缺刊登為事實表，連接日期、地區、雇主、職務與任職條件維度。技能維度與刊登透過橋接表連接，以單向關聯及 DAX 計算覆蓋率、提及率、薪資和摘要。[資料清理](docs/DataCleaning.md) · [星形模型](docs/StarSchema.md)

## 開啟與重新整理

1. 下載完整專案，保留報表、語意模型與資料目錄的相對位置。使用能開啟 PBIP／PBIR 的 Windows 版 Power BI Desktop 開啟 [CareerCompass.pbip](CareerCompass.pbip)。
2. 進入「轉換資料 → 管理參數」，把 `DataFolder` 指到本機的 `data\processed\20261204-235434-skills-reviewed` 完整目錄。例如 `C:\Projects\CareerCompass\data\processed\20261204-235434-skills-reviewed`。原工作區預設為 `D:\CareerCompass` 下的對應目錄。參數可接受末尾斜線。
3. 確認目錄內有 `vacancies_market.csv`、`skill_dictionary.csv`、`vacancy_skills.csv`。按「關閉並套用」後重新整理。重新整理只讀既有快照，不需重新呼叫 API。
4. 在右側選工作地區、職務分類或任職條件，三頁切片器同步。Desktop 編輯模式可用 Ctrl＋點擊觸發畫布導覽與清除篩選。[報表操作指南](docs/dashboard.md) · [V1.0 驗收](docs/acceptance.md)

[下載四表分析 Excel](CareerCompass_AnalysisData.xlsx) · [下載 V1.0 穩定單檔 PBIX](CareerCompass-V1.0.pbix) · [繁體中文資料字典](docs/DataDictionary.md)

## 資料限制與後續規劃

單期、單平台快照只代表本次查詢與分類範圍。刊登薪資來自雇主公開的區間，實際給付未知；有效樣本少於 7 筆時，報表保留樣本數與狀態。經驗組的職務組成可能不同。技能辨識取決於刊登文字、字典與原文證據，多數提及未明確標為必要或加分。

交付後可擴充多期快照及去重規則，再進行市場趨勢分析；職涯探索與履歷比對可在建立可驗證的技能標準後加入。AI 技能擷取需先以已複核原文評估準確度。大規模資料擴充和自動部署列入後續規劃。
