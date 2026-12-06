# 正式版驗收

| 指標 | 整理前 | 正式版 |
| --- | ---: | ---: |
| 唯一刊登／企業／名額 | 364／240／807 | 364／240／807 |
| 有效月薪／區間中點中位數 | 158／NT$40,000 | 158／NT$40,000 |
| 主表欄數 | 64 | 32 |
| 待確認職務 | 27 | 26 |
| 技能字典／唯一關聯 | 126／460 | 128／462 |
| 有技能證據的刊登 | 163（44.8%） | 164（45.1%） |

四筆職務依原文修訂。其中一筆由未分類歸入網路管理，三筆歸入資訊維運。新增 CCTV 加分與 Proxmox VE 一般提及。仍有 200 筆未辨識技能，未對所有刊登完成獨立人工標註。[職務變更](../data/rules/role_reviews.csv) · [當期統計](../data/processed/20261204-235434-skills-reviewed/skill_review_summary.json)

Python 從正式 XML 離線產生資料，核對每組技能關聯的來源片段、主外鍵及薪資基準。Desktop 已開啟 PBIP 驗收副本並重新整理，三個頁籤均可顯示，SQL 長條點選後提及率為 35／364（9.6%），技能辨識覆蓋率仍為 45.1%。最新 PBIX 由該次重新整理後的 Desktop 另存。

本輪仍待手動複驗：跨頁篩選、畫布導覽與清除按鈕、鑽研、Ctrl 多選、DAX 邊界情境、異機 DataFolder，及單檔 PBIX 在另一部電腦開啟。

## 重建與封存

移除歷史資料目錄後連續執行兩次離線流程，六個輸出檔的 SHA-256 與重跑前一致。正式原始快照與整理前 Git 版本相同。四張 Excel 工作表逐格與匯出資料比對。PBIX 封裝可讀，內含 DataModel 與三頁報表定義。

| 從正式分支移出的內容 | 用途與處置 |
| --- | --- |
| CareerCompass.pbix、CareerCompass-Desktop.pbix | 早期原型與先前三頁備份，由本次重新整理並另存的單檔取代。 |
| data/raw 下的 20261204-000000、20261204-235000、probes、v2-alternatives、v2-query-check | 早期採集、試查與替代來源評估。正式重跑只讀 20261204-235434。 |
| data/processed 下的 20261204-000000、20261204-235434 | 歷史比較及複核前中間資料，必要技能證據與修訂規則已整理至 data/rules。 |
| collect.py、collect_v2.py、clean_jobs.py、clean_jobs_v2.py、check_quality.py、review_skills.py | 正式入口及其共用模組接手解析、清理、分類、技能證據與驗證。 |
| design/ | 舊設計稿及示意圖，報表畫面改用 docs/screenshots 的三頁 Desktop 實圖。 |

整理前的完整目錄可由 Git 提交 dd044d1 回復。
