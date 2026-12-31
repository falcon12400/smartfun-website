# AGENTS.md — 聰明動 SMART FUN 教具網站

給在這個專案工作的 AI（Claude、Codex、Antigravity 等）與協作者的共同規則。開始工作前先讀完。

## 位置（以這裡為準）

| 內容 | 位置 |
|---|---|
| 網站程式（唯一正式版） | 本資料夾 `D:\VSCode\smartfun-website`，分支 `gh-pages`（GitHub Pages 從這裡發布） |
| 網站素材（教具照、去背圖、3D 素材） | `D:\Document\聰明動\網頁\素材\` |
| SMART FUN Logo（以這張為準） | `D:\Document\聰明動\網頁\素材\Logo\`；網站內 `assets/img/logo-smartfun.png` |
| 設計稿、風格提案、參考網站截圖 | `D:\Document\聰明動\網頁\設計\` |
| AI 重繪成果（含真實照片衍生圖） | `D:\Document\聰明動\網頁\AI重繪\` |
| LINE 教案群組相簿下載 | `D:\Document\聰明動\課表教案\<日期 主題 器材>\` |
| 舊版試作（不要改） | `D:\Document\聰明動\網頁\封存\網頁試作-2026-11-18\` |
| 詳細工作紀錄 | `D:\VSCode\conversation-management\claude-handover\聰明動教具網站-Claude工作紀錄.md` |

工具與 SDK 放 `E:\DevTools\`，不要裝在 C 槽；Python 套件用專案 `.venv`。

## 分工與發布

- 同時維護的對話：Claude「聰明動教具網站」、Codex「整理聰明動工作室資料」（`codex:01a04381-5c3d-7293-a1e5-3be031c00b92`）、Antigravity「聰明動教具網站」。
- 不同時改同一個檔案：開工前先看 `git status` 與分支，各自開分支工作；要協作經使用者轉達，或用本機整合平台傳訊（`node D:\VSCode\local-hub\src\cli.mjs send ...`）。
- 發布＝合併進 `gh-pages` 並推送。使用者 2026-11-23 決定：改完**直接發布**（含 AI 重繪示意圖），有問題再退回，不用先確認。

## 隱私（重要）

- 這個 GitHub 倉庫是**公開**的。**不要提交**：LINE 相簿照片、拍到幼兒或老師的真實照片、任何姓名、私人聯絡方式、本機內網位址。
- 從真實照片用 AI 重繪、人物已換成 AI 小朋友的示意圖**可以**放上網站（使用者 2026-11-23 決定，不用另外確認）。
- 只提交：程式、程式產生的圖、AI 重繪示意圖、商品照（只有教具、沒有人）。
- 網站上的聯絡方式由使用者決定；目前是使用者提供的 LINE 加好友連結 `https://line.me/ti/p/NvVe6gwYGX`（2026-11-25，放在聯絡頁、首頁、手機選單）。

## 內容規則（使用者已決定）

- **網站目的**：給買教具的老師靈感，讓老師覺得「原來這個教具可以這樣玩」。
- **玩法不加標籤、不做篩選**（類型、年齡等都拿掉，2026-11-24 使用者與老師決定）；**該教具比較特別的玩法排前面**。需要副器材、大空間等限制寫在完整玩法的「需要準備」。
- **玩法不標固定時間**（要看年齡與人數）。
- **不使用版權角色**（米奇、哆啦A夢等）當故事主題，改用原創或通用情境。
- **教具名稱以 LINE 教案相簿為準**（2026-11-23）；使用者打字的簡稱不覆寫正式名稱。
- **正式玩法只用該教具本身的零件**。需要其他器材的玩法（例如聰明搖滾圈＋平衡木）標成「搭配玩法」，放到未來的「器材搭配」專區或教具頁的補充區，並註明需要的器材。由兩種器材組成的東西（例如舊「跨欄組」＝半圓平衡木＋U型槓片）不列成單一教具。
- 聰明搖滾圈：拱片 ×2、六角柱 ×4、半圓柱 ×1；不附平衡木。舊稱「弧形模組」的是另一件教具「動動平衡組」的零件。
- 教具頁用真實照片與寫實示意圖，**不顯示 3D 模型**（2026-11-24 起）；3D 只拿來畫構圖草稿。
- 網站內容（教具說明、年齡、玩法）目前多為**示意**，正式內容由工作室提供。

## 設計流程

- **先美術、後工程**：先出畫面設計稿給使用者挑，再照稿實作。
- **手機版與電腦版分開設計**（760px 以下切換）。
- 網站只留 G 溫暖品牌風格（暖色系），首頁直接進 G；A、E 已移除（2026-11-23）。

## 教案示意圖流程（目前最佳做法）

1. 從 LINE 教案相簿挑**老師示範**、動作清楚的照片；照片沒有的擺法，可先用 `_tools/` 的 3D 草稿排構圖（例如 `_tools/ring-posts.html`，免生圖額度）。
2. 用 Antigravity（生圖模型）畫成寫實版：
   - 照片來源：先只保留操作教具的人與教具（白底），再把人物改成約 5 歲小朋友，背景只畫乾淨的體能教室，不要文字與商標。
   - 3D 草稿來源：照草稿的構圖、零件數與人數寫實化。注意小朋友與教具的比例（老師示範照的教具會偏小）。
3. 成果放 `D:\Document\聰明動\網頁\AI重繪\`；選定的版本縮圖後放進網站（例如 `assets/photos/rock/real-*.jpg`），直接發布。
4. 畫風：使用者 2026-11-23 選定「寫實攝影風」（明亮木地板教室、自然光、約 5 歲小朋友、淡彩三角旗），參考 `D:\Document\聰明動\網頁\AI重繪\2026-11-22-聰明搖滾圈\風格E-寫實攝影-鑽山洞.png`。

## 圖片載入加速（2026-11-26）

- 網頁先載壓縮小圖 `assets/v/…-s.webp`（寬 400），載完再依實際顯示大小換成 `-m`（800）或 `-l`（1600）；手機只會換到 m。程式在 `assets/catalog.js`（`V()`、`IMG()`、`PHOTO()`）。
- 圖片放在 `assets/img`、`assets/photos`、`assets/plays` 照舊用原圖檔名（png/jpg），程式網址也照舊寫原圖；**換圖或加圖後，提交前一定要跑** `node _tools/make-variants.mjs`（只處理新圖或內容改過的圖，約幾秒），把 `assets/v` 一起提交。**沒跑的話網站會繼續顯示舊圖**（新圖則會改載原圖、比較慢）。指令：`node _tools/make-variants.mjs`。
- 壓縮版還沒產生時網頁會自動改載原圖，不會壞。
- 新寫的頁面要顯示這些圖，網址請經過 `IMG()`／`PHOTO()`／`V()`，不要直接寫原圖路徑。

## 本機預覽

```
node serve.mjs            # http://127.0.0.1:8720/
```

## 正式網站讀資料庫（2026-12-02）

- 使用者 12/2 決定「教具編輯」頁（/edit/）正式上線，用來修改線上網頁。正式 /g/ 的首頁與教具頁載入 `assets/live-data.js`，從 Firebase `smartfunTest/`（公開可讀）取得編輯過的器材與關卡，蓋在程式內建內容上；讀不到、超過 4 秒、或資料庫 `seeded` 不是 true 時，維持程式內建內容。
- **第一次上線要由管理員登入編輯頁，按「⋯」→「初始化資料庫並讓正式網站改讀資料庫」**：把程式內建內容整批寫進資料庫並設 `seeded:true`（之前資料庫只有部分關卡：p06 1 個、p01/p03/p05/p19 為 0）。初始化後內容以資料庫為準，`assets/plays.js`、`catalog.js` 的變更不會再自動反映到正式網站；編輯頁對「資料庫沒有關卡的器材」會沿用內建內容。

## 關卡草稿（2026-12-02，使用者 #1166）

- 生圖腳本跑完後要**自動產生關卡草稿**，只有使用者與老師看過覺得可以的才公開。關卡物件加 `draft: true` 就是草稿：正式網站（`assets/live-data.js`）不顯示；編輯頁會用虛線框標「草稿（未公開）」，點該關卡按「✅ 公開這一關」才拿掉 `draft`、出現在正式網站。
- 腳本寫入方式：資料庫已初始化（`seeded:true`），內容以資料庫為準，所以草稿要寫進 Firebase `smartfunTest/activities/<器材id>-<NN>`（NN 接在該器材現有關卡後面，兩位數），欄位同其他關卡（name、intro、steps、photos、type、age、limit、skills、props、safety…，照片用雲端硬碟縮圖網址 `https://drive.google.com/thumbnail?id=<代碼>&sz=w1600`），另加 `equipmentId`、`order`、`active:true`、`draft:true`。用本機 firebase-cli：`node E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js database:update /smartfunTest/activities <json檔> --project smartfunyearendparty`（Git Bash 要加 `MSYS_NO_PATHCONV=1`）。不要直接改 `assets/plays.js`（初始化後不會反映到正式網站）。
- 關卡名稱、說明、步驟由腳本依照片先草擬，不確定的寫「（待確認）」，不使用版權角色，玩法不標固定時間，只用該教具自己的零件（見內容規則）。

## 編輯測試頁 /edit/（2026-12-01）

- 版面與正式教具頁完全相同（`edit/item.html` 是 `g/item.html` 加上編輯層，沿用 `assets/item.js` 畫面），**點到哪個元件，畫面底部才出現該元件的選項**：文字（教具名稱／一句話介紹／說明／適合年齡、關卡名稱／簡介、步驟、安全提醒、難度、能力）可編輯；關卡可上移／下移／複製／新增／刪除；照片可前後移／新增／刪除（貼 Google 雲端硬碟分享連結，不上傳）；步驟可上下移／新增／刪除；封面可更換。
- **本機不留資料（2026-12-02 使用者決定）**：一定要用 Google 登入且在白名單內才看得到、改得了（沒登入只看到登入畫面，避免使用者以為每個帳號各有一份）；每次開頁面都從資料庫載入，修改自動存回資料庫（全部帳號共用同一份），器材與相簿對應表也存在資料庫 `smartfunTest/folderMap`。已移除匯出／匯入 JSON、全部重設、localStorage；復原只在該分頁有效。不會改到正式 /g/ 網站。
- 檔案：`edit/index.html`（首頁，同正式版）、`edit/item.html`、`edit/edit.js`、`edit/edit.css`。與 Firebase 的 `/test/`、`/admin/` 互不相干。
- **照片清單（編輯頁「新增照片」從雲端硬碟挑）**：dit/drive-manifest.json 由 py -3 _tools/drive_manifest.py 讀本機 Google Drive for Desktop 快取產生（免金鑰），列出 聰明動器材網頁 底下的圖片（檔名＋檔案代碼）。**每次把新照片上傳到雲端硬碟後執行一次（加 --wait 300 等同步），再發布**。因為清單進公開倉庫，工具不列入「修改前」資料夾（LINE 相簿原照）與檔名含 LINE_ALBUM／總覽／比對 的檔案。
- **器材與相簿對應表** dit/map.html（頂端選單「器材與相簿對應表」進入）：每個器材選一個雲端硬碟相簿（預設用名稱自動對應；可手動指定或「不對應」），存在該裝置 localStorage 的 folderMap，也會跟著匯出／匯入；「新增照片」依此直接顯示對應相簿縮圖。
- **編輯頁連資料庫（2026-12-02）**：dit/cloud.js 連既有 Firebase Realtime Database 的 smartfunTest/（equipment、activities；正式 /g/ 不受影響，/test/ 會顯示）。不登入也能「從資料庫載入」；用 Google 登入且 UID 在 smartfunAdmins/ 白名單內時，修改會自動存到資料庫（器材 quipment/<id>、關卡 ctivities/<id>-NN，刪除的關卡會一併移除），「⋯」有「全部儲存到資料庫」「從資料庫載入」。照片仍只存雲端硬碟連結。登入失敗訊息會指出缺什麼（已授權網域 falcon12400.github.io、啟用 Google 登入、白名單）。

## 回報問題（2026-12-02，使用者 #1222）

- 編輯頁登入畫面與「⋯」選單有「回報問題給管理員」：使用者描述問題後，連同操作紀錄（登入狀態、網路、分頁、JS 錯誤、上次開頁的紀錄；不含密碼）寫進 Firebase `smartfunReports/<推送代碼>`。規則：任何人可新增、不能改寫，只有管理員讀得到。
- 看回報：`node E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js database:get /smartfunReports --project smartfunyearendparty`（Git Bash 加 `MSYS_NO_PATHCONV=1`）；處理完可 `database:remove` 該筆。

## 照片重生說明（2026-12-04，使用者 #1508）

- 編輯頁點玩法照片，底部有「📝 重生說明」：寫下這張圖哪裡不對、希望怎麼改（例如「鎚桿被大腿夾住」），依雲端硬碟檔案代碼存在 Firebase `smartfunTest/photoNotes/<檔案代碼>`（已有說明時按鈕顯示「✓」）。只有雲端硬碟的照片能寫。
- 讀說明：`node E:/DevTools/firebase-cli/node_modules/firebase-tools/lib/bin/firebase.js database:get /smartfunTest/photoNotes --project smartfunyearendparty`（Git Bash 加 `MSYS_NO_PATHCONV=1`）；檔案代碼對照 `edit/drive-manifest.json`。
- 依說明重生：把說明整理成該玩法規格的 `occlusion`（被遮住的教具部分）或 `forbid_extra`（gemini-web-automation 的 specs/equipment.json），不要把單張照片的動作描述直接塞進通用提示詞；重生後在說明處註記已處理（或清除說明）。

## 照片狀態與審核（2026-12-07，使用者 #1609）

- 編輯頁頂端「🖼 審核」（`edit/review.html`）列出全部照片，排序：🔁 待生圖（含審核沒過、尚未生圖）→ 👀 待審核 → ✅ 已完成（收合）→ 🚫 已隱藏（收合）。教具頁點照片也能按「✅ 完成」「🔁 重生」。
- 審核清單會把原始照片與生圖並排（點圖放大比較）：靠檔名 `<原照檔名>_v01_…` 對 `smartfunPrivate/driveOriginals`。**上傳新原照後**要跑 `py -3 _tools/drive_manifest.py --originals-out <暫存檔>`，再 `database:update /smartfunPrivate <暫存檔>`（暫存檔不要提交），否則沒有原圖可比。
- 存在 Firebase `smartfunTest/photoStatus/<雲端硬碟檔案代碼>`＝`done`｜`review`｜`redo`。沒標記時：已公開關卡的照片算 `done`，草稿算 `review`。
- **生圖時先處理**：`photoStatus` 為 `redo` 的照片（搭配 `photoNotes` 的說明），再做沒有照片的關卡。讀取：`database:get /smartfunTest/photoStatus`。
- **重生完成後**：新圖換掉該關的舊圖，寫 `photoStatus/<新代碼>`＝`review`（不寫的話，已公開關卡的新圖會被當成已完成），並清掉舊代碼的 `photoStatus` 與 `photoNotes`。

## 共用腳本（2026-12-08，使用者 #1689／#1695）

重複性工作用同一支腳本，不要各 AI 自己做一套。

- 重生照片：`py -3 _tools/redo.py`（`--list` 只看清單）。點兩下版：`D:\Document\聰明動\網頁\重生照片.bat`。參考圖只吃 `AI重繪\_遮臉參考\<原照檔名>.jpg`；缺的要先遮臉放進去，腳本不會送原照。生圖先走 Gemini 網頁版、不行才用 Codex 桌面版的 codex.exe。
- 下載聊天室影片：`_tools/line_chat_videos.py`（先在電腦版 LINE 點開聊天室）。影片存倉庫外。
- 比例參考：使用者認可比例的成品圖放 `AI重繪\_比例參考\<器材編號>.jpg`，redo.py 會一起附給模型（2026-12-08 #1699：聰明三明治以「山丘跨站平衡走」為準，原照常因拍攝角度讓教具顯得過大）。

## 原照處理優先順序（2026-12-08，使用者 #1869）

- **先處理饅頭老師相簿**的原照；**教案分享群組**的照片除非使用者要求，否則暫不生圖、不上傳。
- 審核頁已分成兩區；來源靠檔名判斷（`edit/edit.js` 的 `GROUP_ALBUM`），群組有新相簿上傳雲端時要補進去。

## 換封面（2026-12-08，使用者 #1887）

- **一律用** `py -3 _tools/set_cover.py <器材編號> <圖片路徑>`：圖片放雲端硬碟、資料庫 `equipment/<id>/image` 指向新圖，重新整理就看得到。
- **不要**再覆蓋 `assets/img` 檔案後發布來換封面（要等發布與瀏覽器暫存）。
- 熔斷（2026-12-09，使用者要求「一直被拒絕要停」）：同一張失敗 2 次就跳過；連續 2 次沒圖會寫 `AI重繪\_redo.paused` 整個暫停，有新的待重生項目時自動解除，或 `py -3 _tools/redo.py --resume`。
- 額度保護：Codex 5 小時或每週用量到 85% 就不生圖；快重置時（5 小時剩 30 分、每週剩 4 小時內）放行。數字在 `redo.py` 的 `QUOTA_WINDOWS`。
- 選路（2026-12-09）：`redo.py` 生圖先走 Gemini 網頁版（平台瀏覽器），連續 2 次失敗冷卻 60 分鐘改 Codex；成品由臨時對話驗一次（agy → Claude／Codex），規則在 `_tools/engines.py`。
- 封面對照（2026-12-09，使用者 #2005）：雲端硬碟每個器材有 `封面_<id>_商品照.jpg`（原本商品照）與 `封面_<id>_vNN.jpg`（繪製版），編輯頁「換封面」排最上面。新增器材時兩種都要放；商品照檔名不要用「原圖」（清單工具會當真人原照排除）。
- 生圖結果判斷（2026-12-09，使用者 #2011）：成功要有成功依據（拿到檔案）、失敗要有失敗依據（明確拒絕／錯誤），兩者都沒有算「未知」：請臨時對話協助判斷、記在 `AI重繪\_unknown.json`，累積 3 次傳訊息給「聰明動教具網站」修判斷規則。改判斷邏輯時不要把「沒看到」當成失敗。
- 兩段式生圖（2026-12-09，使用者 #2029～#2032）：`redo.py` 預設先把人物局部轉成 2D 卡通（鎖姿態、教具不動），再轉成全新寫實人物；兩步都附固定的「統一教室風格」提示詞（`CLASS_STYLE`）。備註提到教具長相時，第 2 步才附商品照。`--single` 可用舊單段式。
- 選路三層（2026-12-09，使用者 #2058～#2060）：Gemini 網頁版 → agy 生圖（`engines.AgyImage`，經平台臨時推論呼叫 image-generator；額度看 `/api/v1/quota` 的 antigravity 5h／7d 與 images.exhausted／estimate.remaining；503／額度不足冷卻 30 分鐘，連續 2 次沒圖冷卻 1 小時，不寫 `_redo.paused`）→ Codex。`--no-agy` 可略過。
- 多引擎平行（2026-12-09，使用者 #1161/#1163 經 agy）：排程入口仍是單一 `redo.py`，它同時啟動四個獨立 worker（gemini、chatgpt、agy、codex；`--engine X` 可單獨測試），各有各的冷卻（`_gemini_cooldown.json`、`_chatgpt_cooldown.json`、`_agy_cooldown.json`、Codex 額度保護）。共享認領 `AI重繪/_claims.json`（`_tools/claims.py`，20 分鐘沒更新就回收）：畫之前先認領，引擎額度用完或進冷卻就立刻釋放給別的引擎，`_stage1` 的步驟成果跨引擎接續；認領後再讀一次待辦，已被別家畫完的不重畫。`publish()` 用 `_publish.lock` 一次一個。失敗紀錄跨引擎共用（`_redo.state.json`），連續失敗的熔斷依引擎分開（`_redo.<引擎>.paused`；`_redo.paused`＝全部暫停）。測試：`py -3 _tools/test_redo_workers.py`。
- 協調平台（2026-12-10，使用者 #2154 要做大的）：草案在 `D:\VSCode\conversation-management\claude-handover\生圖協調平台-架構提案.md`，放 `_tools/coord/`，分三階段。階段 1（已做）：`_tools/coord/resilient.py` 呼叫層（連不到／502／503／504 指數退避 5→60 秒、同請求編號重送、不算失敗；503 內容是容量／額度不足算真失敗），已套到 agy 生圖；測試 `py -3 _tools/coord/test_resilient.py`。階段 1 還差網頁版生圖的 clientRequestId（agy 在 platform_runner 加 client_request_id）。階段 2＝SQLite 佇列，階段 3＝常駐＋看門狗＋健康檢查。每階段完成先給使用者看。
- 協調平台階段 2、3（2026-12-10，使用者 #2162）：`_tools/coord/state.py` 工作筆記本（`AI重繪/_coord/coord.sqlite`：attempts／events）——送出前記下請求名稱，程式或電腦重開後同一步沿用（不多生一張）；認領與 worker 鎖依行程是否還在立刻回收。入口 `redo.py` 兼看門狗（worker 當掉自動重啟 3 次；整支死掉由原本每 3 分鐘的排程叫起，排程不用改）。`_tools/coord/status.py` 把各引擎狀態寫到 `smartfunTest/genStatus`（公開可讀，只放引擎、代號、關卡名、時間），手機狀態頁 `edit/status.html`（編輯頁頂端「🎨 生圖」）。手動暫停：`AI重繪/_redo.paused` 寫任何文字＝全部暫停、不啟動 worker、**永遠不自動解除**（程式熔斷寫的是 JSON，有新項目會自動解除）。測試：`py -3 _tools/coord/test_coord.py`。
- **agy 生圖停用**（2026-12-10 平台管理員 #2177）：臨時推論是唯讀單回合推論，不可叫它生圖、寫檔或跑指令（`redo.py` 的 `AGY_ENABLED=False`）。等平台提供生圖類型的工作（需使用者同意）再開。實際運作中的引擎：gemini、chatgpt、codex。
- 各模型跑自己的兩步（2026-12-10，使用者 #2235）：`_stage1` 依引擎分開、不跨引擎接續；ChatGPT／Codex 的第 2 步另用紀實攝影描述（`REAL_DOC`／`ROOM_DOC`），第 1 步一律把衣服換成與原照不同的顏色。
- 四管道用量紀錄（使用者 #2169，持續記）：`AI重繪/_coord/usage.jsonl`（只增不刪：ok／fail／unknown／blocked／resumed），看報表 `py -3 _tools/coord/usage.py`；狀態頁顯示今天次數與「生幾次後被擋、多久恢復」。每次生圖另記 `_coord/draws.jsonl`（引擎、步驟、完整提示詞、參考圖、成品檔名；只存本機），查某張：`py -3 _tools/coord/usage.py p01-23`。「次」是一次生圖呼叫（兩步流程的一張圖＝2 次）。
- **重繪精修全盤檢視與逐張複查**（2026-12-16，使用者 #3267）：審核頁標「重繪」的照片不再由 `redo.py` 自動生圖（12/12 `89f2a4c` 改為 `notify_redo` 通知 Antigravity 對話做針對性精修；通知對象 `REDO_OWNER` 已改指向永久 ID `hub:74165077`（對應新對話 `agy:beae19fc-6e8d-4727-8a46-c7a094df5b3c`））。每次收到重繪需求時，先**全盤檢視整份器材資料夾與所有相關留言**，找出整批共通問題（如原版 Logo、教具形狀／擺放方向、背景風格等）統一規劃修圖策略；**每畫完並上架一張後，立刻重新讀取一次 Firebase 的 `photoStatus` 與 `photoNotes`**，確認使用者有無陸續新增備註或標記新項目，再決定下一張怎麼修。Antigravity 看圖／驗圖一律透過平台臨時對話（`cli.mjs ephemeral`），不直接讀圖檔進對話。
- **三關 12 點驗圖與最多 3 次自動重試**（2026-12-16，使用者 #3300/#3303/#3307）：共用模組 `_tools/qa_gates.py`（測試 `py -3 _tools/test_qa_gates.py`），已整合進 `_tools/redo.py` 並可供手動精修呼叫（`py -3 _tools/qa_gates.py check --aid <關卡> --orig <原照> --image <新圖>`）。全部走低成本臨時對話，前關未過即早退：①**第 1 關【器材本體】**（必附原照＋官方商品照＋規格檔：幾何截面與功能、粗細厚度比例、霧面 EVA 材質與條紋層數、零件數與擺向）→ ②**第 2 關【攝影機姿態與地板背景】**（俯仰角與重力／垂直柱、地板木紋與消失點陰影、遠近透視身高比例、洞內外背景一致與無鏡子雜物）→ ③**第 3 關【人物互動與 Logo】**（Logo 維持原版閃電風格且順平面透視自然融合即過關、5 歲真實童臉非大人臉／卡通、動作互動與專注感、肢體無穿幫）。任一關打槍就將具體原因寫回提示詞自動重生，**最多生 3 次**；三次皆不過關**不上架**，存報告至 `AI重繪/_qa_reports/`、記進 `_qa_escalated.json` 避免排程無限重試，並透過平台通知回報使用者。
- **全站三關 QA 純體檢腳本**（2026-12-16，使用者 #3314/#3315）：`_tools/audit_site_qa.py` 可掃描正式網站所有公開且未隱藏照片（只檢不改圖、支援斷點續跑與多路平行；有遮臉原照者走完整三關對照，無遮臉原照者改對照官方商品照＋規格書＋原版 Logo，絕不送未遮臉原照）。輸出放本機 `AI重繪/_qa_audit/<run>/`（`results.jsonl`、`report.md`、`failed.json`），不提交公開倉庫。指令：`py -3 _tools/audit_site_qa.py --run site-20261216 --workers 2`。


## 三圖對照：重繪舊照片先當候選（2026-12-16，使用者 #3319／#3323）

- **重繪「已有的照片」不可直接改 `activities/<id>/photos`**：新圖放雲端硬碟後，只寫 `smartfunTest/photoCandidate/<舊鍵>` = `{new:"<新檔案代碼>", aid:"<關卡id>", by:"redo|agy", at:<毫秒>, qa:{pass:true, summary:"..."}}`。審核頁「🆕 新舊對照」由使用者按採用／保留／再重繪。
- `<舊鍵>`＝審核頁 `statusKey`：雲端照片是檔案代碼；相對路徑舊照片是 `"x_" + 路徑把 . $ # [ ] / 換成 _`（例 `x_p01_real-3-balance_jpg`）。
- `photoPrev/<新代碼>` = `{old:"<舊鍵>", src:"<舊照片在 photos 裡的原字串>", aid, at}`，按採用時由審核頁寫入，供「還原舊版」使用；腳本不用寫。
- `photoKeepLog/<紀錄代碼>`（2026-12-31，使用者 #6180）：在「🆕 新舊對照」按「↩ 保留舊版」時，審核頁彈窗讓使用者勾選常用原因／填寫補充說明，並將 `{key, newId, aid, eq, at, reasons?, note?, oldNote?, qaSummary?}` 寫入 `smartfunTest/photoKeepLog/`（同時保留清除前的原 `photoNotes` 體檢理由 `oldNote` 供日後校正 `_tools/qa_gates.py` 審核誤判），也會同步摘要寫進 `smartfunHistory`。
- 沒有舊圖的新關卡照舊直接 append＋`photoStatus=review`，不走候選。

## 關卡影片（2026-12-17，使用者 #3408、#3415）

- 關卡可放影片：`smartfunTest/activities/<關卡id>/videos` = `["<雲端硬碟影片檔案代碼>"]`（可多支）。影片會排在該關照片相簿的最前面（左右箭頭／圓點和照片一起切換，使用者 #3445），點封面用網站自己的播放器（Video.js 8，`assets/vendor/videojs/`）播 `assets/videos/<代碼>.mp4`。雲端硬碟只存原始檔，不直接播（雲端播放器在手機上黑畫面）。
- 上架步驟：① `python _tools/add_video.py <原始影片> <雲端代碼>` 產生 MP4 與封面；② commit 並 push `assets/videos/` 的兩個檔，等 GitHub Pages 更新；③ 再寫 `videos` 欄位。
- 播放器選擇（使用者 #3431）：現用 Video.js，備案是 Plyr、Vidstack（兩者都已停止積極開發）。
- 寫入用 `database:set /smartfunTest/activities/<關卡id>/videos <json檔>`，只動這個欄位，寫完再讀一次確認。沒有 `videos` 的關卡畫面不變。
- 分工：網頁程式由網站 Claude 改；影片上架（雲端與寫 `videos`）由 Antigravity 做。

## 器材借還紀錄（2026-12-18，使用者 #3672～#3682）
- 公開頁 /loans/（免登入、不從教具網站連結）、審核頁 /loans/review.html（管理員）。資料位置、舊記事本台帳（2017-2023）、匯入工具與讀取腳本的完整清單：`D:\Document\聰明動\借還紀錄\說明.md`。
- 公開版 Firebase `smartfunTest/equipmentLoans` 只放日期、時間、登記老師、器材、借還、數量，留言原文只放管理員區 `smartfunPrivate/equipmentLoans`。
- 匯入：`python _tools/loans_import.py <掃描輸出.txt>`（會合併、不刪舊紀錄）。

## 新增器材的完整步驟（2026-12-19，使用者 #3798：磁力棒在後台看不到）
- 事故：agy 只把磁力棒（p29）、軟式滾輪（p30）寫進 Firebase，沒登記到 `assets/catalog.js` 內建清單；編輯頁與正式網站過去只認「內建清單有的器材」，所以後台看不到。
- 已修：`edit/cloud.js` 與 `assets/live-data.js` 現在會把「資料庫有、內建清單沒有」的器材自動補進清單（需有 name；cat 要用現行 6 類＋課程分享；草稿請設 `draft:true`）。之後新增器材只要寫進 `smartfunTest/equipment/<id>`（含 name、cat、desc、skills、age、draft:true）與 `smartfunTest/activities/<id>-NN` 即可出現在後台。
- 仍要做：封面與商品照放雲端硬碟（見「封面對照」）；`cat` 一定要是現行分類，否則分類頁看不到。
