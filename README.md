# 流亡圖鑑 POE2 v0.6

繁體中文非官方資料站，包含遊俠專區、資料索引、製作模擬、流派比較、筆記及備份。遊俠資料為人工整理快照，並非即時排行；技能、裝備及天賦完整資料更新尚未接入。

## GitHub Pages
Settings → Pages → Build and deployment → Source → GitHub Actions。Actions → Refresh POE2 data and deploy → Run workflow。預設每小時 UTC 第 17 分鐘執行（GitHub 可能延遲）。POE2_CONTACT 可在 Actions Variables 設定；預設使用公開專案網址作為 API 聯絡方式。快照由 poe2-data 分支保存，勿手動修改；更新失敗保留舊資料。七天歷史、24 小時漲跌待累積資料後顯示。

## 本機
Python 3.10+，設定 POE2_CONTACT 為公開聯絡方式，執行 python serve.py，瀏覽 http://127.0.0.1:8765/。測試：python -m unittest test_sync.py。

## 來源
- https://poe2db.tw/tw/
- https://poe.ninja/docs/api （僅公開行情 API）
- https://partner.steamgames.com/doc/webapi/ISteamNews
- https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases

行情非台服專屬；PoB2 工具版本不等於遊戲版本。製作模擬不提供真實詞綴權重。網站未冒用官方身分。
