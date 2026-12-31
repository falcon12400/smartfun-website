// 編輯測試版 v2：畫面和正式的教具頁一模一樣，點到哪個元件，下面才跳出該元件的選項。
// 重要：資料只存在 Firebase 資料庫（全部帳號共用同一份）；本機不留資料。一定要用白名單帳號登入才看得到、改得了。照片不上傳，只記 Google 雲端硬碟分享連結。
(() => {
  const RESTORE = "smartfunEditRestore";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const clone = o => JSON.parse(JSON.stringify(o));
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // ───────── 儲存層 ─────────
  const Store = {
    data: { products: {}, plays: {}, folderMap: {}, photoMarks: {}, photoNotes: {}, photoStatus: {}, noteQuick: [], photoRedo: {}, redoSettings: {}, photoCandidate: {}, photoPrev: {}, updatedAt: null },
    undo: [],
    save() { this.data.updatedAt = new Date().toISOString(); Ui.status(); window.SmartFunCloud?.changed(); },
    snapshot() { this.undo.push(JSON.stringify(this.data)); if (this.undo.length > 30) this.undo.shift(); },
    undoOne() { const s = this.undo.pop(); if (!s) return false; this.data = JSON.parse(s); this.save(); return true; },
  };
  // 復原需要跨頁面重新載入：把「上一步」存在 sessionStorage
  const UNDO_KEY = "smartfunEditUndo";
  const pushUndo = () => { try { const a = JSON.parse(sessionStorage.getItem(UNDO_KEY) || "[]"); a.push(JSON.stringify(Store.data)); while (a.length > 30) a.shift(); sessionStorage.setItem(UNDO_KEY, JSON.stringify(a)); } catch { /* */ } };
  const popUndo = () => { try { const a = JSON.parse(sessionStorage.getItem(UNDO_KEY) || "[]"); const s = a.pop(); sessionStorage.setItem(UNDO_KEY, JSON.stringify(a)); return s ? JSON.parse(s) : null; } catch { return null; } };

  // ───────── Google 雲端硬碟連結 → 圖片網址 ─────────
  const DRIVE_ID = [/drive\.google\.com\/file\/d\/([\w-]{20,})/, /drive\.google\.com\/(?:open|uc|thumbnail)\?(?:[^#]*&)?id=([\w-]{20,})/, /lh3\.googleusercontent\.com\/d\/([\w-]{20,})/, /docs\.google\.com\/[^/]+\/d\/([\w-]{20,})/];
  function parsePhoto(raw) {
    const t = String(raw || "").trim();
    if (!t) return null;
    for (const re of DRIVE_ID) { const m = t.match(re); if (m) return { src: `https://drive.google.com/thumbnail?id=${m[1]}&sz=w1600`, drive: m[1] }; }
    if (/drive\.google\.com\/drive\/folders\//.test(t)) return { error: "這是資料夾連結，請貼單一張照片的分享連結" };
    if (/^[\w-]{25,}$/.test(t)) return { src: `https://drive.google.com/thumbnail?id=${t}&sz=w1600`, drive: t };
    if (/^https:\/\/\S+$/i.test(t)) return { src: t };
    return { error: "看不懂這個連結：請貼 Google 雲端硬碟的檔案分享連結（或 https 開頭的圖片網址）" };
  }
  const parsePhotos = text => String(text || "").split(/[\s,，]+/).filter(Boolean).map(parsePhoto);

  // ───────── 資料（預設＋本機修改）─────────
  // 程式內建的原始內容（在資料庫內容蓋上去之前先備份）：「初始化」「還原」要用它，不能用已被資料庫蓋過的 PRODUCTS/PLAYS
  const BASE_PRODUCTS = typeof PRODUCTS !== "undefined" ? clone(PRODUCTS) : [], BASE_PLAYS = typeof PLAYS !== "undefined" ? clone(PLAYS) : {};
  const baseProduct = id => BASE_PRODUCTS.find(p => p.id === id);
  const defaultPlays = id => (BASE_PLAYS[id] || []).map(pl => {
    const c = clone(pl); c.photos = c.photos?.length ? c.photos : (c.photo ? [c.photo] : []); delete c.photo; return c;
  });
  const playsOf = id => Store.data.plays[id] || defaultPlays(id);
  const ensurePlays = id => (Store.data.plays[id] ||= defaultPlays(id));
  const productPatch = id => (Store.data.products[id] ||= {});
  const productOf = id => ({ ...clone(baseProduct(id) || {}), ...(Store.data.products[id] || {}) });
  function applyOverlay() {   // 必須在頁面程式讀資料之前執行
    PRODUCTS.forEach(p => {
      const o = Store.data.products[p.id]; if (o) { Object.assign(p, o); if (o.cover) p.image = o.cover; }
      if (Store.data.plays[p.id]) PLAYS[p.id] = Store.data.plays[p.id].map(x => ({ type: "", age: [], limit: [], skills: [], props: [], steps: [], ...x }));
    });
  }

  // ───────── 照片狀態 ─────────
  // photoStatus/<代碼>："done" 已完成｜"review" 待審核｜"redo" 要重生。沒標記時：已公開關卡的照片算已完成，草稿的算待審核。
  const ST = { cand: "🆕 新舊對照", redo: "🔁 待生圖", review: "👀 待審核", none: "🖼 老師相簿未生圖", empty: "📭 還沒有圖的關卡", done: "✅ 已完成", hidden: "🚫 已隱藏", group: "📁 教案群組（暫不處理）" };
  // 原照來源：教案分享群組的相簿名稱（使用者 #1869：除非要求，否則不處理）；其餘是饅頭老師的相簿
  const GROUP_ALBUM = /^LINE_ALBUM_(11\d-|匹克球_261123|半圓專注石_261123)/;
  const statusKey = src => parsePhoto(src)?.drive || "x_" + String(src).replace(/[.$#\[\]\/]/g, "_").slice(-300);
  const statusOf = (src, pid, play) => {
    const k = statusKey(src);
    if ((Store.data.photoMarks || {})[k] === "hide") return "hidden";
    return (Store.data.photoStatus || {})[k] || (play && !play.draft && productOf(pid).draft !== true ? "done" : "review");
  };
  // 草稿關卡裡「真的審核過關」的：至少一張照片標了完成（待審核、重生、隱藏都不算）
  const passedDrafts = id => playsOf(id).filter(pl => pl.draft && (pl.photos || []).some(s => statusOf(s, id, pl) === "done")).length;
  const setStatus = (src, v) => { const k = statusKey(src); (Store.data.photoStatus ||= {})[k] = v; if ((Store.data.photoMarks ||= {})[k] === "hide") delete Store.data.photoMarks[k]; };

  // ───────── 重生說明（含常用說明，最多 5 句，大家共用）─────────
  const QUICK_MAX = 5;
  const quickNotes = () => {
    const q = Store.data.noteQuick;
    return (q && q.length ? q : [...new Set(Object.values(Store.data.photoNotes || {}))]).slice(0, QUICK_MAX);
  };
  // 用過的排前面；整段都是由常用句組成時不另外新增，避免清單塞滿組合句
  const rememberNote = text => {
    const old = quickNotes(), parts = text.split("；").map(s => s.trim()).filter(Boolean);
    const used = parts.every(p => old.includes(p)) ? parts : [text];
    Store.data.noteQuick = [...new Set([...used, ...old])].slice(0, QUICK_MAX);
  };
  const FLOWS = [["", "照預設"], ["A", "A　純白去背（不留原教室）"], ["B", "B　保留透視，最後換背景"], ["AB", "A、B 各生一張"]];
  const PARTS = [["background", "背景"], ["people", "人物"], ["equipment", "教具"]];
  const KEEP_REASONS = [
    "舊圖原本就沒問題（體檢誤判）",
    "新版器材形狀／細節反而不對",
    "新版人物／動作／表情變差",
    "新版背景／構圖變差",
    "新版 Logo 反而畫壞",
    "兩張差不多，留舊版即可",
  ];
  const redoLabel = o => o && (o.parts?.length || o.flow) ? "⚙ " + [o.flow ? "流程" + o.flow : "", o.parts?.length ? "只重繪" + o.parts.map(k => PARTS.find(p => p[0] === k)?.[1]).join("、") : ""].filter(Boolean).join("・") : "";
  function keepDialog(label, oldAuditNote, onSave) {
    const wrap = document.createElement("div"); wrap.id = "ed-note-dlg";
    wrap.innerHTML = `<div class="nd-box"><b>↩ 保留舊版${label ? `（${esc(label)}）` : ""}</b><p>記下保留舊版的原因，方便之後調整 AI 審核標準（可複選或填寫，未填也可直接保留）。</p>${oldAuditNote ? `<div class="nd-old"><small>原體檢／重繪理由</small><div>${esc(oldAuditNote)}</div></div>` : ""}<div class="nd-chips">${KEEP_REASONS.map(r => `<button type="button" class="nd-chip" data-r="${esc(r)}">${esc(r)}</button>`).join("")}</div><textarea rows="3" placeholder="補充說明（選填，例如：舊圖本來就符合規格，體檢誤判…）"></textarea><div class="nd-b"><button type="button" data-a="cancel">取消</button><button type="button" data-a="ok">確認保留舊版</button></div></div>`;
    document.body.appendChild(wrap);
    const ta = $("textarea", wrap), picked = new Set();
    wrap.addEventListener("click", e => {
      const chip = e.target.closest(".nd-chip");
      if (chip) {
        const r = chip.dataset.r;
        if (picked.has(r)) { picked.delete(r); chip.classList.remove("on"); }
        else { picked.add(r); chip.classList.add("on"); }
        return;
      }
      const b = e.target.closest("button[data-a]"); if (!b) return;
      wrap.remove();
      if (b.dataset.a === "ok") onSave(ta.value.trim().slice(0, 1000), { reasons: [...picked] });
    });
  }
  function noteDialog(old, label, onSave, oldOpts = {}) {
    const wrap = document.createElement("div"); wrap.id = "ed-note-dlg";
    wrap.innerHTML = `<div class="nd-box"><b>📝 重生說明${label ? `（${esc(label)}）` : ""}</b><p>寫下這張圖哪裡不對、希望怎麼改。</p><textarea rows="4"></textarea><div class="nd-q"></div><div class="nd-o"><small>生圖流程</small><div>${FLOWS.map(([v, n]) => `<label><input type="radio" name="nd-flow" value="${v}" ${(oldOpts.flow || "") === v ? "checked" : ""}> ${n}</label>`).join("")}</div><small>只重繪哪裡（都不勾＝整張重做）</small><div>${PARTS.map(([v, n]) => `<label><input type="checkbox" value="${v}" ${(oldOpts.parts || []).includes(v) ? "checked" : ""}> ${n}</label>`).join("")}</div></div><div class="nd-b"><button type="button" data-a="clear">清除說明</button><button type="button" data-a="cancel">取消</button><button type="button" data-a="ok">儲存說明</button></div></div>`;
    document.body.appendChild(wrap);
    const ta = $("textarea", wrap), box = $(".nd-q", wrap); ta.value = old;
    const draw = () => {
      const list = quickNotes();
      box.innerHTML = list.length ? "<small>常用說明（點一下加入）</small>" + list.map((n, i) => `<span><button type="button" data-use="${i}">${esc(n)}</button><button type="button" data-del="${i}" aria-label="移除這句">✕</button></span>`).join("") : "";
    };
    draw();
    wrap.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      const list = quickNotes();
      if (b.dataset.use) { const n = list[+b.dataset.use]; if (!ta.value.includes(n)) ta.value = ta.value.trim() ? `${ta.value.trim()}；${n}` : n; return; }
      if (b.dataset.del) { list.splice(+b.dataset.del, 1); Store.data.noteQuick = list; Store.save(); return draw(); }
      wrap.remove();
      if (b.dataset.a === "ok") { const v = ta.value.trim().slice(0, 1000); if (v) rememberNote(v); const flow = wrap.querySelector("input[name=nd-flow]:checked")?.value || "", parts = [...wrap.querySelectorAll(".nd-o input[type=checkbox]:checked")].map(x => x.value); onSave(v, { ...(flow ? { flow } : {}), ...(parts.length ? { parts } : {}) }); }
      if (b.dataset.a === "clear") onSave("", {});
    });
  }

  // ───────── 編輯紀錄（誰、何時、改了什麼；可依類型／器材／關卡篩選）─────────
  async function initHistory() {
    await window.SmartFunCloud.gate();
    const root = $("#ed-root"), C = window.SmartFunCloud, { ref, query, orderByChild, limitToLast, get } = C.api;
    const pad = n => String(n).padStart(2, "0");
    const day = t => { const d = new Date(t); return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()}`; };
    const KINDS = { command: "🗣 人工指令", review: "👀 人工審核", edit: "✏️ 編輯內容", photo: "🖼 照片", redo: "🔁 重繪", upload: "⬆️ 上傳／抓取", album: "📷 老師相簿", comment: "💬 留言", system: "⚙️ 系統" };
    root.innerHTML = '<p class="ed-empty">讀取中…</p>';
    let rows;
    try {
      const snap = await get(query(ref(C.db, "smartfunHistory"), orderByChild("t"), limitToLast(1000)));
      rows = Object.values(snap.val() || {}).sort((a, b) => b.t - a.t);
    } catch (e) { root.innerHTML = '<p class="ed-empty">讀取失敗：' + esc(e.message || e) + "</p>"; return; }
    if (!rows.length) { root.innerHTML = '<p class="ed-empty">還沒有編輯紀錄。</p>'; return; }
    const eqName = id => (PRODUCTS.find(p => p.id === id) || {}).name || id;
    const f = { kind: "", eq: "", act: "" }, ST = "padding:8px;border-radius:10px;border:2px solid #f3e6d3;font-size:15px;max-width:100%";
    const draw = () => {
      const eqs = [...new Set(rows.map(r => r.eq).filter(Boolean))].sort();
      const acts = [...new Set(rows.filter(r => !f.eq || r.eq === f.eq).map(r => r.act).filter(Boolean))].sort();
      const shown = rows.filter(r => (!f.kind || r.kind === f.kind) && (!f.eq || r.eq === f.eq) && (!f.act || r.act === f.act)).slice(0, 300);
      let last = "";
      root.innerHTML = `<h2 style="margin:12px 0 6px">📜 編輯紀錄</h2>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">
          <select id="h-k" style="${ST}"><option value="">全部類型</option>${Object.entries(KINDS).map(([k, v]) => `<option value="${k}"${f.kind === k ? " selected" : ""}>${v}</option>`).join("")}</select>
          <select id="h-e" style="${ST}"><option value="">全部器材</option>${eqs.map(e => `<option value="${esc(e)}"${f.eq === e ? " selected" : ""}>${esc(eqName(e))}</option>`).join("")}</select>
          <select id="h-a" style="${ST}"><option value="">全部關卡</option>${acts.map(a => `<option value="${esc(a)}"${f.act === a ? " selected" : ""}>${esc(a)}</option>`).join("")}</select></div>
        <small>符合 ${shown.length} 筆（最多顯示 300，新的在上面，台灣時間）</small>` +
        (shown.map(r => {
          const d = day(r.t), head = d !== last ? `<h3 style="margin:14px 0 4px">${d}</h3>` : ""; last = d;
          const tags = [KINDS[r.kind] || "", r.eq ? eqName(r.eq) : "", r.act || ""].filter(Boolean).map(x => `<span style="background:#f3e6d3;border-radius:99px;padding:1px 8px;margin-left:4px;font-size:12px">${esc(x)}</span>`).join("");
          const tm = new Date(r.t);
          return head + `<div style="background:#fff;border:2px solid #f3e6d3;border-radius:12px;padding:8px 12px;margin:6px 0"><small>${pad(tm.getHours())}:${pad(tm.getMinutes())}・<b>${esc(r.who)}</b>${tags}</small><div>${esc(r.msg)}</div></div>`;
        }).join("") || '<p class="ed-empty">這個條件沒有紀錄。</p>');
      $("#h-k").onchange = e => { f.kind = e.target.value; draw(); };
      $("#h-e").onchange = e => { f.eq = e.target.value; f.act = ""; draw(); };
      $("#h-a").onchange = e => { f.act = e.target.value; draw(); };
    };
    draw();
  }

  // ───────── 照片審核清單 ─────────
  async function initReview() {
    await window.SmartFunCloud.gate(); applyOverlay();
    const root = $("#ed-root"); let only = "";
    // 雲端硬碟裡還沒生過圖的原照：沒有任何 <原照檔名>_vNN 的成品
    const ungenerated = () => {
      const made = new Set();
      Drive.nodes.forEach(n => (n.files || []).forEach(f => { const m = f.name.match(/^(.*?)_v\d+/); if (m) made.add(m[1].replace(/[.$#\[\]\/]/g, "_")); }));
      const folders = window.SmartFunCloud?.originalFolders || {};
      return Object.entries(window.SmartFunCloud?.originals || {}).filter(([k]) => !made.has(k))
        .map(([k, fid]) => ({ key: k, fid, folder: folders[k] || "其他" }))
        .sort((a, b) => a.folder.localeCompare(b.folder, "zh-Hant") || a.key.localeCompare(b.key, "zh-Hant", { numeric: true }));
    };
    const collect = () => {
      const raw = ungenerated();
      const g = { cand: [], redo: [], review: [], none: raw.filter(x => !GROUP_ALBUM.test(x.key)), empty: [], done: [], hidden: [], group: raw.filter(x => GROUP_ALBUM.test(x.key)) };
      PRODUCTS.forEach(p => {
        const name = productOf(p.id).name || p.name, plays = playsOf(p.id);
        if (!plays.length) g.empty.push({ pid: p.id, name, empty: "還沒有玩法" });
        plays.forEach((pl, i) => {
          const photos = pl.photos?.length ? pl.photos : (pl.photo ? [pl.photo] : []);
          if (!photos.length) g.empty.push({ pid: p.id, name, i, play: pl.name, empty: "尚未生圖" });
          photos.forEach((src, ph) => { const cand = (Store.data.photoCandidate || {})[statusKey(src)]; g[cand?.new ? "cand" : statusOf(src, p.id, pl)].push({ pid: p.id, name, i, play: pl.name, ph, src, draft: pl.draft, cand: cand?.new ? cand : null }); });
        });
      });
      return g;
    };
    // 找出生圖用的原始照片：檔名 <原照檔名>_v01_<說明> → 私有清單（只有管理員讀得到）裡的檔案代碼
    await Drive.init();
    const fileName = new Map(); Drive.nodes.forEach(n => (n.files || []).forEach(f => fileName.set(f.id, f.name)));
    const origOf = src => {
      const fid = parsePhoto(src)?.drive || Drive.siteMap?.[src];
      const m = (fileName.get(fid) || "").replace(/\.[^.]+$/, "").match(/^(.*?)_v\d+(?:_.*)?$/);
      return m ? window.SmartFunCloud?.originals?.[m[1].replace(/[.$#\[\]\/]/g, "_")] || "" : "";
    };
    const bigUrl = src => { const fid = parsePhoto(src)?.drive; return fid ? Drive.thumb(fid, 1600) : PHOTO(src, "../"); };
    const fig = (u, label) => `<figure><img src="${esc(u)}" alt="${label}"><figcaption>${label}</figcaption></figure>`;
    function compare(src, title) {
      const o = origOf(src);
      zoom(title, (o ? fig(Drive.thumb(o, 1600), "原圖") : "") + fig(bigUrl(src), "生圖"), o ? "" : "<p>這張找不到對應的原圖。</p>");
    }
    function zoom(title, figures, note = "") {
      const w = document.createElement("div"); w.id = "rv-cmp";
      w.innerHTML = `<div class="rv-ch"><b>${esc(title)}</b></div><div class="rv-cb">${figures}</div>${note}<button type="button" class="rv-close">✕ 關閉</button>`;
      // 手機的返回鍵＝關掉放大畫面；關掉後停在原本看的位置
      const y = scrollY, page = document.documentElement;
      const closed = () => { removeEventListener("popstate", closed); w.remove(); page.style.overflow = ""; scrollTo({ top: y, behavior: "instant" }); requestAnimationFrame(() => scrollTo({ top: y, behavior: "instant" })); };
      history.pushState({ rvCmp: 1 }, "");
      addEventListener("popstate", closed);
      w.addEventListener("click", () => history.back(), { once: true });
      page.style.overflow = "hidden";
      document.body.appendChild(w);
    }
    // ----- 三圖對照：原圖｜線上版｜新版（候選），按了才換上線 -----
    const three = (x, size) => {
      const o = origOf(x.src), fid = parsePhoto(x.src)?.drive;
      return [["原圖", o ? Drive.thumb(o, size) : ""], ["線上版", fid ? Drive.thumb(fid, size) : PHOTO(x.src, "../")], ["新版", Drive.thumb(x.cand.new, size)]];
    };
    const decideBtns = `<div class="rv-b rv-dec"><button type="button" data-dec="adopt" class="on">✅ 採用新版</button><button type="button" data-dec="keep">↩ 保留舊版</button><button type="button" data-dec="redo">🔁 再重繪</button></div>`;
    const candTitle = x => `${x.name}　第 ${x.i + 1} 關 ${x.play}${x.ph ? `（照片 ${x.ph + 1}）` : ""}`;
    const candCard = x => {
      const pics = three(x, 800).map(([label, u], n) => u ? `<button type="button" class="rv-im" data-view="${n}"><img src="${esc(u)}" alt="${label}" loading="lazy"><u>${label}</u></button>` : `<div class="rv-im rv-none">沒有原圖</div>`).join("");
      return `<div class="rv-card rv-cand" data-src="${esc(x.src)}" data-new="${esc(x.cand.new)}"><div class="rv-three">${pics}</div><div class="rv-t"><b>${esc(x.name)}</b><span>第 ${x.i + 1} 關 ${esc(x.play)}${x.ph ? `（照片 ${x.ph + 1}）` : ""}${x.draft ? " <u>草稿</u>" : ""}</span>${x.cand.qa?.summary ? `<p>🤖 ${esc(x.cand.qa.summary)}</p>` : ""}</div>${decideBtns}<a class="rv-go" href="item.html?id=${encodeURIComponent(x.pid)}&play=${x.i + 1}&ph=${(x.ph || 0) + 1}">到這一關 ›</a></div>`;
    };
    let deciding = false;
    async function decide(action, src, newId, title, note, opts) {
      if (deciding) return; deciding = true;
      Ui.toast("儲存中…");
      try {
        await window.SmartFunCloud.decidePhoto(action, action === "restore" ? Store.data.photoPrev[newId]?.old : statusKey(src), newId, note, opts);
        try { sessionStorage.removeItem(UNDO_KEY); } catch { /* */ }   // 復原紀錄裡是換圖前的關卡，留著會把舊照片寫回去
        applyOverlay(); redraw();
        Ui.toast({ adopt: "已換成新版（到「已完成」可以還原舊版）", keep: (note || opts?.reasons?.length) ? "已保留舊版並登記原因" : "已保留舊版", redo: "已退回重繪，線上維持舊版", restore: "已還原舊版" }[action]);
      } catch (err) { alert(`${title || "這張照片"}\n沒有完成：${err.message || err}`); }
      deciding = false;
    }
    function ask(action, x) {
      const src = x.src, id = x.cand.new, title = candTitle(x);
      if (action === "redo") return noteDialog("", title, (v, o) => { if (v) Store.save(); decide("redo", src, id, title, v, o); });
      if (action === "keep") {
        const oldNote = (Store.data.photoNotes || {})[statusKey(src)] || "";
        return keepDialog(title, oldNote, (v, o) => decide("keep", src, id, title, v, o));
      }
      if (confirm(`採用新版？\n${title}\n網站上這張照片會換成新版。`)) decide(action, src, id, title);
    }
    const candOf = c => collect().cand.find(x => x.src === c.dataset.src && x.cand.new === c.dataset.new);
    // 放大：電腦三欄並排；手機一次一張，底部三段在同一個位置原地切換
    function candZoom(x, start) {
      const items = three(x, 1600);
      const w = document.createElement("div"); w.id = "rv-cmp"; w.className = "rv-3";
      w.innerHTML = `<div class="rv-ch"><b>${esc(candTitle(x))}</b></div><div class="rv-cb">${items.map(([label, u]) => u ? `<figure><img src="${esc(u)}" alt="${label}"><figcaption>${label}</figcaption></figure>` : `<figure class="rv-nofig">沒有原圖</figure>`).join("")}</div><div class="rv-seg">${items.map(([label, u], n) => `<button type="button" data-seg="${n}" ${u ? "" : "disabled"}>${label}</button>`).join("")}</div>${decideBtns}<button type="button" class="rv-close">✕ 關閉</button>`;
      const show = n => { $$("figure", w).forEach((f, k) => f.classList.toggle("on", k === n)); $$("[data-seg]", w).forEach((b, k) => b.classList.toggle("on", k === n)); };
      show(items[start]?.[1] ? start : 2);
      const y = scrollY, page = document.documentElement; let next = "";
      const closed = () => { removeEventListener("popstate", closed); w.remove(); page.style.overflow = ""; scrollTo({ top: y, behavior: "instant" }); requestAnimationFrame(() => scrollTo({ top: y, behavior: "instant" })); if (next) setTimeout(() => ask(next, x), 60); };
      history.pushState({ rvCmp: 1 }, "");
      addEventListener("popstate", closed);
      let leaving = false; const leave = () => { if (!leaving) { leaving = true; history.back(); } };
      w.addEventListener("click", ev => {
        const s = ev.target.closest("[data-seg]"); if (s) return show(+s.dataset.seg);
        const d = ev.target.closest("[data-dec]"); if (d) { next = d.dataset.dec; return leave(); }
        if (ev.target.closest(".rv-close")) leave();
      });
      page.style.overflow = "hidden";
      document.body.appendChild(w);
    }
    const prevBtn = x => { const fid = x.src && parsePhoto(x.src)?.drive; return fid && (Store.data.photoPrev || {})[fid]?.src ? `<button type="button" data-restore="${esc(fid)}">↩ 還原舊版</button>` : ""; };
    const card = (x, st) => {
      const href = `item.html?id=${encodeURIComponent(x.pid)}` + (x.i != null ? `&play=${x.i + 1}&ph=${(x.ph || 0) + 1}` : "");
      const fid = x.src && parsePhoto(x.src)?.drive, note = fid ? (Store.data.photoNotes || {})[fid] : "";
      const o = x.src ? origOf(x.src) : "";
      const pic = (u, label) => `<span class="rv-im"><img src="${esc(u)}" alt="${label}" loading="lazy"><u>${label}</u></span>`;
      const img = x.src ? `<button type="button" class="rv-pics${o ? " two" : ""}" data-cmp aria-label="放大比較">${o ? pic(Drive.thumb(o), "原圖") : ""}${pic(fid ? Drive.thumb(fid) : PHOTO(x.src, "../"), o ? "生圖" : "生圖（無原圖可比）")}</button>` : `<div class="rv-im rv-no">${esc(x.empty)}</div>`;
      const btn = (v, label) => `<button type="button" data-set="${v}" class="${st === v ? "on" : ""}">${label}</button>`;
      return `<div class="rv-card" data-src="${esc(x.src || "")}">${img}<div class="rv-t"><b>${esc(x.name)}</b><span>${x.i != null ? `第 ${x.i + 1} 關 ${esc(x.play)}${x.ph ? `（照片 ${x.ph + 1}）` : ""}` : esc(x.empty)}${x.draft ? " <u>草稿</u>" : ""}</span>${note ? `<p>📝 ${esc(note)}</p>` : ""}${fid && redoLabel((Store.data.photoRedo || {})[fid]) ? `<p>${esc(redoLabel((Store.data.photoRedo || {})[fid]))}</p>` : ""}</div>
        ${x.src ? `<div class="rv-b">${btn("done", "✅ 完成")}${btn("redo", "🔁 重生")}${fid ? `<button type="button" data-note="${esc(fid)}">📝 ${note ? "改說明" : "說明"}</button>` : ""}<button type="button" data-hide class="${st === "hidden" ? "on" : ""}">${st === "hidden" ? "取消隱藏" : "🚫 隱藏"}</button>${prevBtn(x)}</div>` : ""}<a class="rv-go" href="${href}">${x.i != null ? "到這一關" : "到這個器材"} ›</a></div>`;
    };
    const rawCards = list => list.map((x, i) => `${i && list[i - 1].folder === x.folder ? "" : `<h3 class="rv-eq">${esc(x.folder)}（${list.filter(y => y.folder === x.folder).length}）</h3>`}<div class="rv-card rv-raw" data-orig="${esc(x.fid)}" data-title="${esc(x.folder)}"><button type="button" class="rv-pics" data-cmp aria-label="放大"><span class="rv-im"><img src="${esc(Drive.thumb(x.fid))}" alt="原圖" loading="lazy"><u>尚未生圖</u></span></button></div>`).join("");
    const listHtml = (g, k) => (k === "none" || k === "group" ? rawCards(g[k]) : k === "cand" ? g[k].map(candCard).join("") : g[k].map(x => card(x, k)).join("")) || '<p class="mp-p">目前沒有。</p>';
    const openSecs = new Set(["cand", "redo", "review"]);   // 已完成、已隱藏排後面並收合
    const render = () => {
      const g = collect(), keys = ["cand", "redo", "review", "none", "empty", "done", "hidden", "group"];
      root.innerHTML = `<h2 class="mp-h">照片審核</h2><p class="mp-p">左邊是原圖、右邊是生圖，點圖可以放大比較。看到不夠好的按「🔁 重生」（可加說明），滿意的按「✅ 完成」。還沒標記時，已公開關卡的照片算已完成、草稿的算待審核。</p>
        <label class="rv-flow">預設生圖流程　<select data-flow>${[["A", "A　純白去背（不留原教室）"], ["B", "B　保留透視，最後換背景"], ["AB", "A、B 各生一張"]].map(([v, n]) => `<option value="${v}" ${((Store.data.redoSettings || {}).flow || "A") === v ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <div class="rv-tabs">${[""].concat(keys).map(k => `<button type="button" data-only="${k}" class="${only === k ? "on" : ""}">${k ? `${ST[k]} ${g[k].length}` : "全部"}</button>`).join("")}</div>`
        + keys.filter(k => !only || only === k).map(k => {
          const open = only === k || openSecs.has(k);
          return `<details class="rv-sec" data-sec="${k}" ${open ? "open" : ""}><summary>${ST[k]}（${g[k].length}）</summary><div class="rv-list">${open ? listHtml(g, k) : ""}</div></details>`;
        }).join("");
      $$(".rv-sec", root).forEach(d => d.addEventListener("toggle", () => {
        const k = d.dataset.sec, l = $(".rv-list", d);
        if (d.open) { openSecs.add(k); if (!l.innerHTML) l.innerHTML = listHtml(collect(), k); } else openSecs.delete(k);
      }));
    };
    const redraw = () => { const y = scrollY; render(); scrollTo(0, y); };   // 保留展開的區塊與捲動位置
    const change = (fn, msg) => { pushUndo(); fn(); Store.save(); redraw(); Ui.toast(msg, true); };
    root.addEventListener("change", e => { if (e.target.matches("[data-flow]")) { (Store.data.redoSettings ||= {}).flow = e.target.value; Store.save(); Ui.toast("已設定預設流程：" + e.target.selectedOptions[0].textContent.trim()); } });
    root.addEventListener("click", e => {
      const t = e.target.closest("[data-only]"); if (t) { only = t.dataset.only; return render(); }
      const c = e.target.closest(".rv-card"); if (!c) return;
      if (c.dataset.orig) { if (e.target.closest("[data-cmp]")) zoom(c.dataset.title + "　尚未生圖", fig(Drive.thumb(c.dataset.orig, 1600), "原圖")); return; }
      const src = c.dataset.src;
      if (c.classList.contains("rv-cand")) {
        const x = candOf(c); if (!x) return;
        const v = e.target.closest("[data-view]"); if (v) return candZoom(x, +v.dataset.view);
        const d = e.target.closest("[data-dec]"); if (d) return ask(d.dataset.dec, x);
        return;
      }
      const rb = e.target.closest("[data-restore]"); if (rb) { if (confirm("還原舊版？\n網站上這張照片會換回採用新版之前的那張。")) decide("restore", src, rb.dataset.restore, $(".rv-t b", c).textContent); return; }
      if (e.target.closest("[data-cmp]")) return compare(src, $(".rv-t b", c).textContent + "　" + $(".rv-t span", c).textContent);
      const s = e.target.closest("[data-set]"); if (s) return change(() => setStatus(src, s.dataset.set), s.dataset.set === "done" ? "已標為完成" : "已標為要重生");
      if (e.target.closest("[data-hide]")) { const k = statusKey(src); return change(() => { const pm = (Store.data.photoMarks ||= {}); if (pm[k] === "hide") delete pm[k]; else pm[k] = "hide"; }, "已更新隱藏狀態"); }
      const n = e.target.closest("[data-note]"); if (n) {
        const fid = n.dataset.note, old = (Store.data.photoNotes || {})[fid] || "";
        return noteDialog(old, $(".rv-t b", c).textContent, (v, o) => change(() => { const pn = (Store.data.photoNotes ||= {}), pr = (Store.data.photoRedo ||= {}); if (v) pn[fid] = v; else delete pn[fid]; if (Object.keys(o).length) pr[fid] = o; else delete pr[fid]; if (v || Object.keys(o).length) setStatus(src, "redo"); }, v || Object.keys(o).length ? "已儲存，並標為要重生" : "已清除說明"), (Store.data.photoRedo || {})[fid] || {});
      }
    });
    Ui.bar(redraw, "照片審核", "review");
    window.__redrawAfterUndo = redraw;
    render();
  }

  // ───────── 共用 UI（頂端細條、提示）─────────
  const Ui = {
    timer: null,
    status() { /* 狀態改由雲端小元件顯示 */ },
    toast(msg, undo) {
      let el = $("#ed-toast"); if (!el) { el = document.createElement("div"); el.id = "ed-toast"; document.body.appendChild(el); }
      el.innerHTML = `<span>${esc(msg)}</span>${undo ? '<button type="button" id="ed-undo-now">復原</button>' : ""}`; el.classList.add("show");
      clearTimeout(this.timer); this.timer = setTimeout(() => el.classList.remove("show"), 4200);
      if (undo) $("#ed-undo-now").onclick = () => doUndo();
    },
    download(name, text) { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "application/json" })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); },
    bar(afterChange, hint, page) {
      const bar = $("#ed-bar"); if (!bar) return;
      bar.innerHTML = `<button type="button" id="ed-cloud" class="ed-cloud"></button><span class="ed-note">✏️ 教具編輯${hint ? `<span class="ed-h1">：${esc(hint)}</span>` : ""}<span class="ed-h1">・修改會自動存到資料庫（全部帳號共用同一份）</span></span><span id="ed-status" class="ed-st"></span>
        <span class="ed-btns">${page === "review" ? '<a href="index.html" class="ed-rvl">‹ 教具</a>' : '<a href="review.html" class="ed-rvl">🖼 審核</a>'}<a href="status.html" class="ed-rvl">🎨 生圖</a><a href="history.html" class="ed-rvl">📜 紀錄</a><button type="button" id="ed-undo">↩ 復原</button><button type="button" id="ed-more">⋯</button></span>
        <div id="ed-menu" hidden><a href="map.html" class="ed-lnk">器材與相簿對應表</a></div>`;
      $("#ed-undo").onclick = () => doUndo();
      $("#ed-more").onclick = e => { e.stopPropagation(); $("#ed-menu").hidden = !$("#ed-menu").hidden; };
      document.addEventListener("click", e => { if (!e.target.closest("#ed-menu,#ed-more")) $("#ed-menu").hidden = true; });
      window.__afterChange = afterChange;
      Ui.status(); window.SmartFunCloud?.render();
    },
  };
  function doUndo() {
    const prev = popUndo();
    if (!prev) { Ui.toast("沒有可復原的步驟"); return; }
    const sameProducts = JSON.stringify(prev.products) === JSON.stringify(Store.data.products);   // 只動到關卡就地重畫，動到教具文字／封面才整頁重載
    Store.data = prev; Store.save(); window.SmartFunCloud?.flush().then(ok => { if (!ok) return; if (sameProducts && window.__redrawAfterUndo) window.__redrawAfterUndo(); else (window.__afterChange || (() => location.reload()))(); });
  }

  // ----- 從雲端硬碟「聰明動器材網頁」資料夾挑照片（不用打字）-----
  const Drive = {
    // 免金鑰：照片清單（檔名＋檔案代碼）放在 edit/drive-manifest.json，上傳照片到雲端硬碟時一併更新
    manifest: null, nodes: new Map(),
    async init() {
      try {
        const r = await fetch("drive-manifest.json", { cache: "no-cache" }); if (!r.ok) return;
        const m = await r.json(); this.manifest = m;
        const reg = n => { this.nodes.set(n.id, n); (n.folders || []).forEach(reg); }; reg(m.root);
      } catch { /* 沒有清單就維持貼連結 */ }
      try { const r = await fetch("site-photo-map.json", { cache: "no-cache" }); if (r.ok) this.siteMap = await r.json(); } catch { /* 沒有對照檔就只認雲端硬碟連結 */ }
    },
    ready() { return !!this.manifest; },
    rootId() { return this.manifest.root.id; },
    rootName() { return this.manifest.root.name; },
    async list(parentId, kind) {
      const n = this.nodes.get(parentId); if (!n) throw new Error("清單裡找不到這個資料夾");
      return kind === "folder" ? n.folders.map(f => ({ id: f.id, name: f.name })) : n.files;
    },
    // 器材名稱和相簿（資料夾）名稱是對應的：不用再選資料夾，直接開該器材的照片
    norm: t => String(t || "").replace(/瑪/g, "馬").replace(/伽/g, "珈").replace(/\s+/g, "").toLowerCase(),
    autoFolder(name) {
      const n = this.norm(name); if (!n || !this.manifest) return null;
      return this.manifest.root.folders.find(f => { const k = this.norm(f.name); return k === n || k.includes(n) || n.includes(k); }) || null;
    },
    // 先看對應表（使用者指定），沒指定才用名稱自動對應；指定 "-" 表示這個器材不對應任何相簿
    folderFor(name, pid) {
      const m = pid && Store.data.folderMap ? Store.data.folderMap[pid] : null;
      if (m === "-") return null;
      if (m && this.nodes.has(m)) return this.nodes.get(m);
      return this.autoFolder(name);
    },
    count(n) { return (n.files || []).length + (n.folders || []).reduce((t, f) => t + this.count(f), 0); },
    startPath(productName, pid) {
      const path = [{ id: this.rootId(), name: this.rootName() }];
      let node = this.folderFor(productName, pid);
      while (node) {
        path.push({ id: node.id, name: node.name });
        node = !node.files.length && node.folders.length === 1 ? node.folders[0] : null;   // 只有一個子資料夾（修改後）就直接進去
      }
      return path;
    },
    thumb: (id, w = 400) => `https://drive.google.com/thumbnail?id=${encodeURIComponent(id)}&sz=w${w}`,
  };



  // ───────── 器材與相簿對應表 ─────────
  async function initMap() {
    await window.SmartFunCloud.gate(); applyOverlay();
    const root = $("#ed-root");
    const render = async () => {
      await Drive.init();
      if (!Drive.ready()) { root.innerHTML = '<p class="ed-empty">還沒有雲端硬碟的照片清單（edit/drive-manifest.json）。</p>'; return; }
      const albums = Drive.manifest.root.folders;
      const used = new Set();
      const rows = PRODUCTS.map(p => {
        const m = Store.data.folderMap[p.id], auto = Drive.autoFolder(p.name), cur = Drive.folderFor(p.name, p.id);
        if (cur) used.add(cur.id);
        const mode = m === "-" ? "none" : (m && Drive.nodes.has(m)) ? "manual" : (auto ? "auto" : "none");
        const status = mode === "manual" ? '<span class="mp-b manual">手動指定</span>' : mode === "auto" ? '<span class="mp-b auto">自動對應</span>' : '<span class="mp-b none">未對應</span>';
        const opts = [`<option value="" ${!m ? "selected" : ""}>自動（${auto ? esc(auto.name) : "找不到同名相簿"}）</option>`]
          .concat(albums.map(a => `<option value="${esc(a.id)}" ${m === a.id ? "selected" : ""}>${esc(a.name)}（${Drive.count(a)} 張）</option>`))
          .concat([`<option value="-" ${m === "-" ? "selected" : ""}>不對應任何相簿</option>`]).join("");
        return `<div class="mp-row" data-pid="${esc(p.id)}"><img src="${esc(IMG(p, "../"))}" alt="" loading="lazy"><div class="mp-n"><b>${esc(p.name)}</b><small>${esc(p.cat)}</small></div>
          <label class="mp-s"><span>對應的相簿</span><select>${opts}</select></label>${status}</div>`;
      }).join("");
      const unused = albums.filter(a => !used.has(a.id));
      root.innerHTML = `<h2 class="mp-h">器材與相簿對應表</h2>
        <p class="mp-p">「新增照片」會依這張表，直接顯示該器材對應相簿的縮圖。平常自動用名稱對應（瑪卡龍＝馬卡龍萬象組、瑜伽滾筒＝瑜珈滾筒），對不上的在這裡指定。</p>
        <div class="mp-list">${rows}</div>
        <h3 class="mp-h3">還沒有對應到器材的相簿</h3>
        ${unused.length ? `<ul class="mp-un">${unused.map(a => `<li><b>${esc(a.name)}</b>（${Drive.count(a)} 張）<small>到上面選一個器材，在它的「對應的相簿」選這個相簿</small></li>`).join("")}</ul>` : '<p class="mp-p">所有相簿都有對應的器材了。</p>'}`;
      $$(".mp-row select", root).forEach(sel0 => sel0.addEventListener("change", () => {
        const pid = sel0.closest(".mp-row").dataset.pid; pushUndo();
        if (sel0.value) Store.data.folderMap[pid] = sel0.value; else delete Store.data.folderMap[pid];
        Store.save(); window.SmartFunCloud.flush().then(() => { render(); Ui.toast("已儲存對應", true); });
      }));
    };
    Ui.bar(() => render(), "器材與相簿對應表");
    window.__afterChange = () => render();
    render();
  }

  // ───────── 首頁 ─────────
  async function initHome() { Ui.bar(() => location.reload()); await window.SmartFunCloud.gate(); applyOverlay(); }

  // ───────── 教具頁（畫面照原樣，點選才出現選項）─────────
  function initItemEditor() {
    // 先登入並從資料庫載入、再改資料，原本的教具頁程式（等 ready）才會畫出修改後的內容
    const id = new URLSearchParams(location.search).get("id") || PRODUCTS[0].id;
    window.SmartFunEdit.ready = (async () => { await window.SmartFunCloud.gate(); applyOverlay(); })();
    // 教具頁的畫面（item.js）要等 ready 之後才畫，所以編輯功能要等畫面出現（#plays 有內容）再啟動，不然標題與虛線框加不上去
    const rendered = () => new Promise(res => { let n = 0; const t = setInterval(() => { if (document.querySelector("#plays > *") || ++n > 100) { clearInterval(t); res(); } }, 50); });
    window.SmartFunEdit.ready.then(rendered).then(() => { if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => setup(id)); else setup(id); });
  }

  function setup(id) {
    Drive.init();
    Ui.bar(() => location.reload(), "點文字、照片或關卡就能修改");
    const body = document.body; body.classList.add("ed-on");
    // 底部選項列與照片連結面板
    const tb = document.createElement("div"); tb.id = "ed-tb"; tb.hidden = true; body.appendChild(tb);   // 浮在選取元件旁邊的小按鈕
    const sheet = document.createElement("div"); sheet.id = "ed-sheet"; sheet.hidden = true; body.appendChild(sheet);

    $("#plays-more")?.click();   // 編輯時一律展開全部關卡
    let sel = null;     // { kind, el, label, ...定位資訊 }
    const cards = () => $$("#plays > .play");
    const mut = fn => { pushUndo(); fn(); Store.save(); };
    // 關卡區就地重畫（不重新載入畫面）：資料改完後，請教具頁程式用最新資料重畫，再補回編輯用的標籤與選取
    const redrawPlays = desc => {
      if (!window.__sfRedrawPlays) return location.reload();   // 保險：沒有重畫功能就退回整頁重新載入
      const open = [], views = {};
      cards().forEach((c, i) => { if ($(".detail", c) && !$(".detail", c).hidden) open.push(i); const v = photoIndexOf(c); if (v) views[i] = v; });
      if (sel) { sel.el.classList.remove("ed-sel"); sel = null; tb.hidden = true; }
      closeSheet();
      window.__sfRedrawPlays(ensurePlays(id).map(x => ({ type: "", age: [], limit: [], skills: [], props: [], steps: [], ...clone(x) })));
      open.forEach(i => { const c = cards()[i]; if (c && $(".detail", c)?.hidden) $(".more", c)?.click(); });
      Object.entries(views).forEach(([i, v]) => { const c = cards()[+i]; if (c) showPhoto(c, v); });
      markEditable();
      const fb = $$("#facts .f b").find(b => /種玩法|整理中/.test(b.textContent)); if (fb) fb.textContent = playsOf(id).length ? playsOf(id).length + " 種玩法" : "整理中";
      const c = desc && desc.idx >= 0 ? cards()[desc.idx] : null;
      if (c) select({ kind: "play", idx: desc.idx, el: c, label: `第 ${desc.idx + 1} 關` });
    };
    window.__redrawAfterUndo = () => redrawPlays(null);
    // 教具封面就地換圖
    const refreshCover = () => { const pp = PRODUCTS.find(x => x.id === id), cv = (Store.data.products[id] || {}).cover; pp.image = cv || (BASE_PRODUCTS.find(x => x.id === id) || {}).image; const im = $(".viewer-photo"); if (im) { im.removeAttribute("data-v-up"); im.src = IMG(pp, "../"); } };
    const reloadWith = desc => {
      const open = [], views = {};
      cards().forEach((c, i) => { if ($(".detail", c) && !$(".detail", c).hidden) open.push(i); const v = photoIndexOf(c); if (v) views[i] = v; });
      try { sessionStorage.setItem(RESTORE, JSON.stringify({ y: scrollY, desc, open, views })); } catch { /* */ }
      (window.SmartFunCloud ? window.SmartFunCloud.flush() : Promise.resolve(true)).then(ok => { if (ok) location.reload(); });
    };
    const photoIndexOf = card => { const imgs = $$(".gallery-image", card); const i = imgs.findIndex(x => x.classList.contains("on")); return Math.max(0, i); };
    const showPhoto = (card, n) => {   // 和原本相簿切換一致
      const imgs = $$(".gallery-image", card); if (!imgs.length) return;
      n = Math.min(Math.max(n, 0), imgs.length - 1);
      imgs.forEach((x, i) => x.classList.toggle("on", i === n));
      $$(".gallery-dot", card).forEach((d, i) => d.classList.toggle("on", i === n));
      const c = $(".gallery-count", card); if (c) c.textContent = `${n + 1} / ${imgs.length}`;
      window.__sfShowPhoto?.(card, n);   // 有影片的關卡：影片排在照片前面，編號要往後推
    };
    // 照片區就地重畫（不重新載入畫面）：photos 是資料裡的照片清單，on 是要顯示第幾張
    const syncGallery = (card, idx, photos, on) => {
      const g = $("[data-gallery]", card); if (!g) return false;
      const first = $(".gallery-image", g), style = first ? first.getAttribute("style") || "" : "", name = (playsOf(id)[idx] || {}).name || "";
      const srcs = photos.length ? photos.map(s => PHOTO(s, "../")) : [V("../assets/plays/" + id + "-" + (idx + 1) + ".png")];
      const n = srcs.length; on = Math.min(Math.max(on, 0), n - 1);
      g.innerHTML = srcs.map((s, i) => '<img class="gallery-image' + (i === on ? " on" : "") + '" src="' + esc(s) + '" style="' + esc(style) + '" alt="' + esc(name) + '玩法示意圖 ' + (i + 1) + '" loading="lazy">').join("")
        + (n > 1 ? '<button class="gallery-nav gallery-prev" type="button" data-gallery-step="-1" aria-label="上一張圖片">‹</button><button class="gallery-nav gallery-next" type="button" data-gallery-step="1" aria-label="下一張圖片">›</button><div class="gallery-dots">'
          + srcs.map((_, i) => '<button class="gallery-dot' + (i === on ? " on" : "") + '" type="button" data-gallery-index="' + i + '" aria-label="查看第 ' + (i + 1) + ' 張圖片" aria-current="' + (i === on ? "true" : "false") + '"></button>').join("")
          + '</div><span class="gallery-count">' + (on + 1) + " / " + n + "</span>" : "");
      return true;
    };

    // ----- 從點到的元素找出「是哪個元件」 -----
    function findTarget(el) {
      const play = el.closest("#plays > .play");
      if (play) {
        const idx = cards().indexOf(play), n = idx + 1;
        if (el.closest("h3")) return { kind: "ptext", idx, f: "name", el: $("h3", play), label: `第 ${n} 關・關卡名稱` };
        if (el.closest("p.in")) return { kind: "ptext", idx, f: "intro", el: $("p.in", play), label: `第 ${n} 關・簡介` };
        const det = el.closest(".detail");
        if (det) {
          const li = el.closest("li"), ol = li && li.closest("ol");
          if (ol) { const s = $$("li", ol).indexOf(li); return { kind: "step", idx, s, el: li, label: `第 ${n} 關・步驟 ${s + 1}` }; }
          if (li) { const t = li.textContent.trim(); const f = t.startsWith("簡單") ? "easier" : t.startsWith("挑戰") ? "harder" : null; if (f) return { kind: "dtext", idx, f, el: li, label: `第 ${n} 關・${f === "easier" ? "簡單一點" : "挑戰一點"}` }; }
          const p = el.closest("p"); if (p) { const h = p.previousElementSibling?.textContent.trim(); const f = h === "安全提醒" ? "safety" : h === "訓練能力" ? "skills" : null; if (f) return { kind: "dtext", idx, f, el: p, label: `第 ${n} 關・${f === "safety" ? "安全提醒" : "訓練能力"}` }; }
          return null;
        }
        if (el.closest("button")) return null;
        if (el.closest(".im")) { const ph = photoIndexOf(play); return { kind: "photo", idx, ph, el: $(".im", play), label: `第 ${n} 關・照片 ${ph + 1}` }; }
        return { kind: "play", idx, el: play, label: `第 ${n} 關` };
      }
      if (el.closest("#name") || el.closest("#tagline") || el.closest("#desc")) {
        const sub = el.closest("#tagline") ? "tagline" : el.closest("#desc") ? "desc" : "name";
        return { kind: "ptxt", f: sub, el: $("#" + sub), label: sub === "name" ? "教具名稱" : sub === "tagline" ? "一句話介紹" : "說明" };
      }
      const fact = el.closest("#facts .f");
      if (fact && $$("#facts .f").indexOf(fact) === 1) return { kind: "ptxt", f: "age", el: $("b", fact), label: "適合年齡" };
      if (el.closest(".frame, #viewer")) return { kind: "cover", el: $(".frame"), label: "教具封面照片" };
      return null;
    }

    // ----- 每張照片左下角的狀態標籤 -----
    const stBadges = () => cards().forEach((c, i) => {
      const im = $(".im", c); if (!im) return;
      const pl = playsOf(id)[i], src = (pl?.photos || [])[photoIndexOf(c)];
      let b = $(".ed-st-b", im); if (!b) { b = document.createElement("span"); im.appendChild(b); }
      const st = src ? statusOf(src, id, pl) : "redo"; b.className = "ed-st-b " + st; b.textContent = ST[st];
    });

    // ----- 排隊生圖的空關卡（草稿、有原照、還沒有圖）先收起來，圖好了自然出現 -----
    const queued = pl => !!(pl?.draft && pl.refBase && !pl.photos?.length && !pl.photo);
    let showQueued = queued(playsOf(id)[Number(new URLSearchParams(location.search).get("play")) - 1]);
    const queueBar = () => {
      let bar = $("#ed-queue");
      if (!bar) {
        bar = document.createElement("div"); bar.id = "ed-queue"; $("#plays").after(bar);
        bar.addEventListener("click", e => { if (e.target.closest("button")) { showQueued = !showQueued; queueBar(); } });
      }
      const n = playsOf(id).filter(queued).length;
      bar.hidden = !n;
      bar.innerHTML = `<span>⏳ ${showQueued ? "" : "另有 "}${n} 關排隊生圖中，圖好了會自動出現</span><button type="button">${showQueued ? "收起" : "顯示"}</button>`;
      cards().forEach((c, i) => c.classList.toggle("ed-queued", !showQueued && queued(playsOf(id)[i])));
    };

    // ----- 頁面最上方的「公開狀態」列：不用先點封面就能公開器材 -----
    const pubBar = () => {
      let bar = $("#ed-pub");
      if (!bar) {
        bar = document.createElement("div"); bar.id = "ed-pub"; $("section.hero").before(bar);
        bar.addEventListener("click", e => {
          if (!e.target.closest("button")) return;
          mut(() => { productPatch(id).draft = productOf(id).draft === true ? false : true; });
          pubBar(); if (sel) renderTb();
          Ui.toast(productOf(id).draft === true ? "已設為草稿（正式網站不顯示）" : "已公開，正式網站看得到了", true);
        });
      }
      const draft = productOf(id).draft === true, n = playsOf(id).filter(pl => pl.draft && !queued(pl)).length;
      bar.className = draft ? "draft" : "";
      bar.innerHTML = `<span><b>${draft ? "🙈 這個器材是草稿，正式網站看不到" : "✅ 這個器材已公開"}</b>${n ? `<i>另有 ${n} 關是草稿，要點進該關按「公開這一關」</i>` : ""}</span><button type="button">${draft ? "✅ 公開這個器材" : "設為草稿"}</button>`;
    };

    // ----- 每個可編輯元件周圍的淡淡虛線框（點選後才出現按鈕）-----
    function markEditable() {
      pubBar();
      // 每個關卡外框左上角加一個「第 N 關」標籤：點它（或卡片空白處）就是選整個關卡
      cards().forEach((c, i) => { let t = $(":scope > .ed-tag", c); if (!t) { t = document.createElement("span"); t.className = "ed-tag"; c.prepend(t); } const dr = playsOf(id)[i]?.draft; c.classList.toggle("ed-draft", !!dr); t.innerHTML = `第 ${i + 1} 關${dr ? "・草稿（未公開）" : ""}<span class="ed-pen" aria-hidden="true">✎</span>`; });
      ["#name", "#desc", "#tagline", "#facts .f:nth-child(2) b", ".frame", "#plays > .play", "#plays .play h3", "#plays .play p.in", "#plays .play .im",
        "#plays .detail ol li", "#plays .detail p", "#plays .detail ul li"].forEach(q => $$(q).forEach(el => {
        if (q === "#tagline" && !el.textContent.trim()) return;
        if (findTarget(el)) el.classList.add("ed-ed");
      }));
      stBadges();
      queueBar();
    }

    // ----- 選取：元件旁邊浮出小按鈕；較少用的功能收在「⋯」裡 -----
    function clearSel() { if (sel) { sel.el.classList.remove("ed-sel"); if (sel.el.isContentEditable) commitText(sel, true); } sel = null; tb.hidden = true; closeSheet(); }
    // ----- 照片「重生說明」：寫下哪裡要改，之後依說明重新生成（依雲端硬碟檔案代碼存在資料庫 photoNotes） -----
    const photoFid = d => { const ph = (playsOf(id)[d.idx]?.photos || [])[d.ph]; const u = typeof ph === "string" ? ph : (ph && (ph.src || ph.url)) || ""; const m = String(u).match(/[?&]id=([\w-]{20,})/) || String(u).match(/\/d\/([\w-]{20,})/); return m ? m[1] : ""; };
    const photoNoteOf = d => { try { const f = photoFid(d); return f ? ((Store.data.photoNotes || {})[f] || "") : ""; } catch { return ""; } };
    function openNoteDialog(d) {
      const fid = photoFid(d); if (!fid) { Ui.toast("只有雲端硬碟的照片可以寫重生說明"); return; }
      noteDialog((Store.data.photoNotes || {})[fid] || "", d.label || "", (v, o) => {
        mut(() => { const pn = (Store.data.photoNotes ||= {}), pr = (Store.data.photoRedo ||= {}); if (v) pn[fid] = v; else delete pn[fid]; if (Object.keys(o).length) pr[fid] = o; else delete pr[fid]; if (v || Object.keys(o).length) setStatus(fid, "redo"); });
        stBadges(); renderTb(); Ui.toast(v || Object.keys(o).length ? "已儲存重生設定" : "已清除說明");
      }, (Store.data.photoRedo || {})[fid] || {});
    }

    function select(d) {
      if (sel && sel.el === d.el) return;
      clearSel(); sel = d; d.el.classList.add("ed-sel");
      const r0 = d.el.getBoundingClientRect();
      if (r0.bottom > innerHeight - 60 || r0.top < 90) d.el.scrollIntoView({ block: "center", behavior: "smooth" });
      renderTb(); setTimeout(place, 380);
    }
    const spec = d => {
      const total = playsOf(id).length;
      switch (d.kind) {
        case "ptext": case "dtext": return { primary: [["edit", "✎ 編輯"]], menu: [] };
        case "ptxt": return { primary: [["edit", "✎ 編輯"]], menu: d.f === "name" ? [["edit-tagline", "✎ 一句話介紹"], ["edit-desc", "✎ 說明"]] : [] };
        case "step": return { primary: [["edit", "✎ 編輯"], ["up", "↑", "", d.s === 0], ["down", "↓"]], menu: [["add", "＋ 下面加一步"], ["del", "🗑 刪除這一步", "danger"]] };
        case "photo": { const pl = playsOf(id)[d.idx], n = (pl?.photos || []).length, st = n ? statusOf(pl.photos[d.ph], id, pl) : "";
          return { primary: [["prev", "◀", "", d.ph === 0], ["next", "▶", "", d.ph >= n - 1], ...(n ? [["st-done", "✅ 完成", st === "done" ? "now" : ""], ["st-redo", "🔁 重生", st === "redo" ? "now" : ""]] : []), ["addphoto", "＋ 照片"], ["note", photoNoteOf(d) ? "📝 重生說明✓" : "📝 重生說明"]],
            menu: [["moveleft", "⇠ 往前排", "", d.ph === 0], ["moveright", "往後排 ⇢", "", d.ph >= n - 1]].concat(n ? [["delphoto", "🗑 刪除這張", "danger"]] : []) }; }
        case "play": return { primary: [["pub", playsOf(id)[d.idx]?.draft ? "✅ 公開這一關" : "🙈 設為草稿"], ["up", "↑ 上移", "", d.idx === 0], ["down", "↓ 下移", "", d.idx >= total - 1]],
          menu: [["dup", "⧉ 複製這一關"], ["addplay", "＋ 在下面新增關卡"], ["del", "🗑 刪除這一關", "danger"]] };
        case "cover": return { primary: [["setcover", "🖼 換封面"], ["pubeq", productOf(id).draft === true ? "✅ 公開這個器材" : "🙈 設為草稿"]], menu: Store.data.products[id]?.cover ? [["clearcover", "還原原本封面"]] : [] };
      }
      return { primary: [], menu: [] };
    };
    const mb = x => `<button type="button" data-a="${x[0]}" class="${x[2] || ""}${x[3] ? " off" : ""}" aria-label="${esc(x[1])}">${x[1]}</button>`;
    function renderTb() {
      const d = sel; if (!d) return;
      if (d.el.isContentEditable) { tb.hidden = true; return; }      // 正在打字時不擋住文字
      const s = spec(d);
      tb.innerHTML = s.primary.map(mb).join("") + (s.menu.length ? `<button type="button" data-a="menu" class="mo" aria-label="更多功能">⋯</button><div class="ed-pop" hidden>${s.menu.map(mb).join("")}</div>` : "");
      tb.hidden = false; place();
    }
    function place() {   // 貼在選取元件的右上角；上方放不下就放進元件裡面
      if (!sel || tb.hidden) return;
      const r = sel.el.getBoundingClientRect(), w = tb.offsetWidth, h = tb.offsetHeight, vw = document.documentElement.clientWidth;
      let top = r.top + scrollY - h - 8; if (r.top - h - 8 < 80) top = Math.max(r.top, 80) + scrollY + 6;
      const left = Math.max(8, Math.min(r.right + scrollX - w, vw - w - 8));
      tb.style.top = top + "px"; tb.style.left = left + "px";
    }
    addEventListener("resize", place);

    // ----- 文字編輯 -----
    function fieldValue(d) {
      const p = d.kind === "ptext" || d.kind === "dtext" ? playsOf(id)[d.idx] : null;
      if (d.kind === "ptxt") return d.f === "age" ? productOf(id).age : productOf(id)[d.f];
      if (d.kind === "ptext") return p[d.f];
      if (d.kind === "dtext") return d.f === "skills" ? (p.skills || []).join("、") : p[d.f];
      if (d.kind === "step") return playsOf(id)[d.idx].steps[d.s];
    }
    function startEdit(d) {
      const el = d.el; el.dataset.orig = el.textContent;
      if (d.kind === "dtext" && (d.f === "easier" || d.f === "harder")) { el.dataset.prefix = d.f === "easier" ? "簡單一點：" : "挑戰一點："; el.textContent = fieldValue(d) || ""; }
      el.contentEditable = "true"; el.focus();
      const r = document.createRange(); r.selectNodeContents(el); r.collapse(false); const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    }
    function commitText(d, silent) {
      const el = d.el; if (!el.isContentEditable) return;
      el.contentEditable = "false";
      const val = el.textContent.replace(/\s+\n/g, "\n").trim();
      const prefix = el.dataset.prefix; delete el.dataset.prefix;
      if (val === (fieldValue(d) || "").trim() && !prefix) { el.textContent = el.dataset.orig; return; }
      mut(() => {
        if (d.kind === "ptxt") { const k = d.f; productPatch(id)[k] = val; }
        else if (d.kind === "ptext") ensurePlays(id)[d.idx][d.f] = val;
        else if (d.kind === "step") ensurePlays(id)[d.idx].steps[d.s] = val;
        else if (d.kind === "dtext") { const p = ensurePlays(id)[d.idx]; if (d.f === "skills") p.skills = val.split(/[、,，\s]+/).filter(Boolean); else p[d.f] = val; }
      });
      if (prefix) el.innerHTML = `<b>${esc(prefix)}</b>${esc(val)}`; else el.textContent = d.f === "skills" ? val : val;
      if (!silent) Ui.toast("已儲存", true);
    }

    // ----- 照片連結面板 -----
    function openSheet(title, onAdd, opts = {}) {
      const useDrive = Drive.ready();
      sheet.innerHTML = `<div class="ed-sh"><b>${esc(title)}</b>
        ${useDrive ? `<div class="ed-tabs"><button type="button" data-tab="drive" class="on">從雲端硬碟選</button><button type="button" data-tab="paste">貼連結</button></div>` : ""}
        <div class="ed-pane" data-pane="drive" ${useDrive ? "" : "hidden"}>${useDrive && !Drive.folderFor(productOf(id).name, id) ? `<p class="ed-nofold">雲端硬碟裡還沒有「${esc(productOf(id).name)}」對應的相簿，下面是其他器材的照片。可以到<a href="map.html">器材與相簿對應表</a>指定，或等照片上傳、清單更新。</p>` : ""}<div class="ed-crumb"></div><div class="ed-drv"><p class="ed-load">讀取中…</p></div></div>
        <div class="ed-pane" data-pane="paste" ${useDrive ? "hidden" : ""}><textarea rows="3" placeholder="貼上 Google 雲端硬碟照片的分享連結（可一次貼多個）"></textarea>
        <small>照片不上傳：只記連結，檔案仍在雲端硬碟。要設成「知道連結的人可檢視」才看得到。</small></div>
        <div class="ed-shb"><button type="button" data-s="cancel">取消</button><button type="button" data-s="ok" class="ok">新增</button></div></div>`;
      sheet.hidden = false;
      const ta = $("textarea", sheet), picked = new Set(); let tab = useDrive ? "drive" : "paste";
      const okBtn = $("[data-s=ok]", sheet), crumb = $(".ed-crumb", sheet), grid = $(".ed-drv", sheet);
      const setOk = () => { okBtn.textContent = tab === "drive" ? (picked.size ? `新增 ${picked.size} 張` : "新增") : "新增"; };
      let draw = () => {}, showHidden = false;
      const usedIds = new Set((opts.used || []).map(x => parsePhoto(x)?.drive || Drive.siteMap?.[x] || Drive.siteMap?.[String(x).replace(/^.*assets\/photos\//, "")]).filter(Boolean));
      let path = useDrive ? Drive.startPath(productOf(id).name, id) : [];
      async function show() {
        crumb.innerHTML = path.map((x, i) => `<button type="button" data-crumb="${i}" ${i === path.length - 1 ? "class=cur" : ""}>${esc(x.name)}</button>`).join('<i>›</i>');
        grid.innerHTML = '<p class="ed-load">讀取中…</p>';
        try {
          const cur = path[path.length - 1].id;
          const [folders, imgs] = await Promise.all([Drive.list(cur, "folder"), Drive.list(cur, "image")]);
          draw = () => {
          // 換封面：這個器材的原圖（商品照）與歷次繪製封面排最上面，方便比對（檔名 封面_<器材>_商品照／_vNN）
          let covers = "";
          if (opts.coverFor) {
            const cur = parsePhoto(productOf(opts.coverFor).cover || "")?.drive || "";
            const listed = Object.entries(Store.data.coverList?.[opts.coverFor] || {}).map(([fid, name]) => ({ id: fid, name }));   // 剛換上、照片清單還沒收到的版本
            const all = new Map([...Drive.nodes.values()].flatMap(n => n.files || []).filter(f => f.name.startsWith(`封面_${opts.coverFor}_`)).concat(listed).map(f => [f.id, f]));
            if (cur && !all.has(cur)) all.set(cur, { id: cur, name: "目前封面" });
            const list = [...all.values()];
            const ver = f => f.name.includes("商品照") ? 1e9 : +((f.name.match(/_v(\d+)/) || [])[1] || 0);
            const tag = f => (f.name.includes("商品照") ? "原圖（商品照）" : ver(f) ? `繪製 第 ${ver(f)} 版` : "繪製") + (f.id === cur ? "・目前使用" : "");
            list.sort((a, b) => ver(b) - ver(a));   // 原圖第一格，接著新版到舊版
            if (list.length) covers = `<h4 class="ed-gh cur">這個器材的封面（原圖和繪製）</h4><div class="ed-thumbs ed-covers">${list.map(f => `<button type="button" class="ed-th${picked.has(f.id) ? " on" : ""}" data-img="${esc(f.id)}"><span class="ed-ti"><img src="${esc(Drive.thumb(f.id, 600))}" alt="${esc(tag(f))}" loading="lazy"><i>✓</i></span><em>${esc(tag(f))}</em></button>`).join("")}</div>`;
          }
          // 新檔名規則：<原照檔名>_v01_<說明>；同一張原照重繪出來的歸成一組，每組第一格是原始照片（僅供對照）
          const nm = f => {
            const base = f.name.replace(/\.[^.]+$/, ""), v = base.match(/^(.*?)_(v\d+)(?:_(.*))?$/);
            if (v) return { play: v[1], orig: true, rest: [v[2], v[3]].filter(Boolean).join(" ") };
            const parts = base.split("_"); return { play: parts.length > 1 ? parts[0] : "其他", rest: parts.length > 1 ? parts.slice(1).join(" ") : base };
          };
          const label = k => { const m = k.match(/^LINE_ALBUM_(.+)_(\d{6})_(\d+)$/); return m ? `${m[1]}　${m[2]}　第 ${m[3]} 張` : k; };
          const origId = k => window.SmartFunCloud?.originals?.[k.replace(/[.$#\[\]/]/g, "_")];
          const thOrig = k => { const oid = origId(k); return `<div class="ed-th orig" title="原始照片（只供對照，不能選）"><span class="ed-ti">${oid ? `<img src="${esc(Drive.thumb(oid))}" alt="原始照片" loading="lazy">` : '<b>原始<br>照片</b>'}<u>原始</u></span><em>原始照片・僅供對照</em></div>`; };
          const curPlay = String(opts.playName || "").trim();
          const isCur = g => curPlay && g !== "其他" && (g.includes(curPlay) || curPlay.includes(g));
          const marks = Store.data.photoMarks || {};
          const isHid = f => marks[f.id] === "hide" && !usedIds.has(f.id);       // 這關已經在用的照片不會被藏起來
          const hiddenN = imgs.filter(isHid).length;
          const groups = new Map();
          imgs.filter(f => (showHidden || !isHid(f)) && !(opts.coverFor && f.name.startsWith(`封面_${opts.coverFor}_`))).forEach(f => { const k = nm(f).play; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(f); });
          const pos = f => marks[f.id] === "hide" ? 2 : marks[f.id] === "star" ? 0 : 1;
          groups.forEach(list => list.sort((a, b) => pos(a) - pos(b)));   // 星星照片排組內最前面、隱藏的排最後
          const hasUsed = k => groups.get(k).some(f => usedIds.has(f.id)), hasStar = k => groups.get(k).some(f => marks[f.id] === "star");
          const rank = k => groups.get(k).every(f => marks[f.id] === "hide") ? 4 : hasUsed(k) ? 0 : isCur(k) ? 1 : hasStar(k) ? 2 : 3;      // 這關已有照片的組最前面，其次有星星的組
          const order = [...groups.keys()].sort((a, b) => rank(a) - rank(b));
          const th = f => { const mk = marks[f.id], used = usedIds.has(f.id);
            return `<div class="ed-tc${mk === "hide" ? " hid" : ""}"><button type="button" class="ed-th${picked.has(f.id) ? " on" : ""}" data-img="${esc(f.id)}" title="${esc(f.name)}"><span class="ed-ti"><img src="${esc(Drive.thumb(f.id))}" alt="${esc(f.name)}" loading="lazy"><i>✓</i>${used ? '<u class="used">這關已有</u>' : mk === "hide" ? '<u class="hidn">已隱藏</u>' : ""}${mk === "star" ? '<s>★</s>' : ""}</span><em>${esc(nm(f).rest)}${mk !== "hide" && (Store.data.photoStatus || {})[f.id] ? `<br>${ST[(Store.data.photoStatus || {})[f.id]]}` : ""}</em></button>
              <div class="ed-mk"><button type="button" data-mark="star" data-fid="${esc(f.id)}" class="${mk === "star" ? "on" : ""}">${mk === "star" ? "★" : "☆"}</button><button type="button" data-mark="hide" data-fid="${esc(f.id)}" class="${mk === "hide" ? "on" : ""}">${mk === "hide" ? "取消隱藏" : "🚫 隱藏"}</button></div></div>`; };
          grid.innerHTML = covers + (hiddenN || showHidden ? `<label class="ed-showh"><input type="checkbox" data-showh ${showHidden ? "checked" : ""}> 顯示已隱藏的照片（${hiddenN}）</label>` : "") + (folders.length ? `<div class="ed-fold">${folders.map(f => `<button type="button" data-fold="${esc(f.id)}" data-name="${esc(f.name)}">📁 ${esc(f.name)}</button>`).join("")}</div>` : "")
            + order.map(k => `<h4 class="ed-gh${isCur(k) ? " cur" : ""}">${esc(label(k))}${hasUsed(k) ? "<small>這關已有</small>" : isCur(k) ? "<small>這一關</small>" : ""}${hasStar(k) ? "<small class=st>★</small>" : ""}</h4><div class="ed-thumbs">${groups.get(k).some(f => nm(f).orig) ? thOrig(k) : ""}${groups.get(k).map(th).join("")}</div>`).join("")
            + (!imgs.length && !folders.length ? '<p class="ed-load">這個資料夾沒有照片。</p>' : "");
          };
          draw();
        } catch (e) { grid.innerHTML = `<p class="ed-load err">${esc(e.message)}<br><small>請確認資料夾已設成「知道連結的人可檢視」。可先改用「貼連結」。</small></p>`; }
      }
      if (useDrive) show(); else setTimeout(() => ta.focus(), 50);
      setOk();
      sheet.onchange = e => { if (e.target.matches("[data-showh]")) { showHidden = e.target.checked; draw(); } };
      sheet.onclick = e => {
        const t = e.target.closest("[data-tab]"); if (t) { tab = t.dataset.tab; $$("[data-tab]", sheet).forEach(x => x.classList.toggle("on", x === t)); $$("[data-pane]", sheet).forEach(x => x.hidden = x.dataset.pane !== tab); setOk(); if (tab === "paste") ta.focus(); return; }
        const cr = e.target.closest("[data-crumb]"); if (cr) { path = path.slice(0, +cr.dataset.crumb + 1); return show(); }
        const fo = e.target.closest("[data-fold]"); if (fo) { path.push({ id: fo.dataset.fold, name: fo.dataset.name }); return show(); }
        const mk = e.target.closest("[data-mark]");   // 推薦（星星）／隱藏：全部管理員共用，存在資料庫
        if (mk) { const fid = mk.dataset.fid, kind = mk.dataset.mark, pm = (Store.data.photoMarks ||= {}); if (pm[fid] === kind) delete pm[fid]; else pm[fid] = kind; Store.save(); return draw(); }
        const im = e.target.closest("[data-img]"); if (im) { const fid = im.dataset.img, had = picked.has(fid); if (opts.coverFor) { picked.clear(); $$("[data-img]", sheet).forEach(x => x.classList.remove("on")); } had ? picked.delete(fid) : picked.add(fid); im.classList.toggle("on", picked.has(fid)); return setOk(); }   // 封面只能選一張
        const a = e.target.closest("[data-s]")?.dataset.s; if (e.target === sheet || a === "cancel") return closeSheet();
        if (a === "ok") {
          if (tab === "drive") { if (!picked.size) return Ui.toast("請先點選要加入的照片"); const srcs = [...picked].map(id => Drive.thumb(id, 1600)); closeSheet(); return onAdd(srcs); }
          const rs = parsePhotos(ta.value); if (!rs.length) return Ui.toast("請先貼上照片連結"); const bad = rs.find(r => r.error); if (bad) return Ui.toast(bad.error); closeSheet(); onAdd(rs.map(r => r.src));
        }
      };
    }
    function closeSheet() { sheet.hidden = true; sheet.innerHTML = ""; }

    // ----- 動作 -----
    const move = (arr, i, d) => { const j = i + d; if (j < 0 || j >= arr.length) return false; [arr[i], arr[j]] = [arr[j], arr[i]]; return true; };
    const blankPlay = () => ({ name: "新關卡", photos: [], intro: "", steps: [""], safety: "", easier: "", harder: "", skills: [], props: [], limit: [], type: "", age: [] });
    function act(a) {
      const d = sel; if (!d) return;
      if (a === "close") return clearSel();
      if (a === "menu") { const pop = $(".ed-pop", tb); if (pop) { pop.hidden = !pop.hidden; place(); } return; }
      if (a === "edit") { startEdit(d); return renderTb(); }
      if (a === "edit-tagline" || a === "edit-desc") { const f = a === "edit-tagline" ? "tagline" : "desc"; const el = $("#" + f); clearSel(); select({ kind: "ptxt", f, el, label: f === "tagline" ? "一句話介紹" : "說明" }); el.classList.add("ed-sel"); startEdit(sel); return renderTb(); }
      const P = () => ensurePlays(id);
      if (d.kind === "photo" && a === "note") return openNoteDialog(d);
      if (d.kind === "photo" && (a === "st-done" || a === "st-redo")) { const src = (playsOf(id)[d.idx]?.photos || [])[d.ph]; if (!src) return; mut(() => setStatus(src, a === "st-done" ? "done" : "redo")); stBadges(); renderTb(); return Ui.toast(a === "st-done" ? "已標為完成" : "已標為要重生（可按「重生說明」寫要改哪裡）"); }
      if (d.kind === "play") {
        if (a === "pub") { mut(() => { const pl = P()[d.idx]; if (pl.draft) delete pl.draft; else pl.draft = true; }); const c = cards()[d.idx], dr = P()[d.idx].draft; if (c) { c.classList.toggle("ed-draft", !!dr); const tg = $(":scope > .ed-tag", c); if (tg) tg.innerHTML = `第 ${d.idx + 1} 關${dr ? "・草稿（未公開）" : ""}<span class="ed-pen" aria-hidden="true">✎</span>`; } Ui.toast(dr ? "已設為草稿（正式網站不顯示）" : "已公開，正式網站看得到了"); pubBar(); return renderTb(); }   // 不用重新載入畫面
        if (a === "up" && d.idx > 0) { mut(() => move(P(), d.idx, -1)); return redrawPlays({ idx: d.idx - 1 }); }
        if (a === "down" && d.idx < playsOf(id).length - 1) { mut(() => move(P(), d.idx, 1)); return redrawPlays({ idx: d.idx + 1 }); }
        if (a === "dup") { mut(() => { const c = clone(P()[d.idx]); c.name += "（複製）"; P().splice(d.idx + 1, 0, c); }); return redrawPlays({ idx: d.idx + 1 }); }
        if (a === "addplay") { mut(() => P().splice(d.idx + 1, 0, blankPlay())); return redrawPlays({ idx: d.idx + 1 }); }
        if (a === "del") { const pl = P()[d.idx]; if (!confirm(`刪除第 ${d.idx + 1} 關「${pl.name}」？（可以按「復原」救回）`)) return; mut(() => P().splice(d.idx, 1)); return redrawPlays(null); }
      }
      if (d.kind === "photo") {
        const arr = () => (P()[d.idx].photos ||= []);
        const card = cards()[d.idx], n = arr().length;
        if (a === "prev" || a === "next") {      // 只切換目前看的照片，不重繪、不改順序
          const to = d.ph + (a === "next" ? 1 : -1); if (to < 0 || to >= n) return;
          showPhoto(card, to); stBadges(); d.ph = to; d.label = `第 ${d.idx + 1} 關・照片 ${to + 1}`; return renderTb();
        }
        const refresh = to => { d.ph = to; d.label = `第 ${d.idx + 1} 關・照片 ${to + 1}`; syncGallery(card, d.idx, arr(), to); stBadges(); renderTb(); };   // 就地更新，不重新載入
        if (a === "moveleft" && d.ph > 0) { mut(() => move(arr(), d.ph, -1)); return refresh(d.ph - 1); }
        if (a === "moveright" && d.ph < n - 1) { mut(() => move(arr(), d.ph, 1)); return refresh(d.ph + 1); }
        if (a === "delphoto") { mut(() => arr().splice(d.ph, 1)); return refresh(Math.max(0, d.ph - 1)); }
        if (a === "addphoto") return openSheet(`第 ${d.idx + 1} 關：新增照片`, srcs => { const at = arr().length; mut(() => arr().push(...srcs)); refresh(at); }, { playName: P()[d.idx].name, used: arr() });
      }
      if (d.kind === "step") {
        const arr = () => P()[d.idx].steps;
        const card = cards()[d.idx], ol = d.el.parentElement;   // 就地更新，不重新載入
        if (d.el.isContentEditable) commitText(d, true);
        const relabel = () => { d.label = `第 ${d.idx + 1} 關・步驟 ${d.s + 1}`; renderTb(); setTimeout(place, 0); };
        if (a === "up" && d.s > 0) { mut(() => move(arr(), d.s, -1)); ol.insertBefore(d.el, d.el.previousElementSibling); d.s -= 1; return relabel(); }
        if (a === "down" && d.s < arr().length - 1) { mut(() => move(arr(), d.s, 1)); ol.insertBefore(d.el.nextElementSibling, d.el); d.s += 1; return relabel(); }
        if (a === "add") { mut(() => arr().splice(d.s + 1, 0, "（新步驟，點一下編輯）")); const li = document.createElement("li"); li.className = d.el.className.replace(/\bed-sel\b/g, "").trim(); li.textContent = "（新步驟，點一下編輯）"; d.el.after(li); return select({ kind: "step", idx: d.idx, s: d.s + 1, el: li, label: `第 ${d.idx + 1} 關・步驟 ${d.s + 2}` }); }
        if (a === "del") { mut(() => arr().splice(d.s, 1)); d.el.remove(); sel = null; return select({ kind: "play", idx: d.idx, el: card, label: `第 ${d.idx + 1} 關` }); }
      }
      if (d.kind === "cover") {
        if (a === "setcover") return openSheet("更換教具封面", srcs => { mut(() => { productPatch(id).cover = srcs[0]; }); refreshCover(); renderTb(); }, { coverFor: id });
        if (a === "pubeq") { mut(() => { productPatch(id).draft = productOf(id).draft === true ? false : true; }); pubBar(); return renderTb(); }
        if (a === "clearcover") { mut(() => { delete productPatch(id).cover; }); refreshCover(); return renderTb(); }
      }
    }

    // ----- 事件 -----
    tb.addEventListener("click", e => { const a = e.target.closest("button")?.dataset.a; if (a && !e.target.closest(".off")) act(a); });
    document.addEventListener("click", e => {
      if (e.target.closest("#ed-tb,#ed-sheet,#ed-bar,#ed-toast,#ed-menu,#ed-pub")) return;
      if (e.target.closest("[data-gallery-step],.gallery-dot,.gallery-video,.play-video,.more,.sf-menu-toggle,#sf-mobile-drawer,.rel,.crumb a,a.logo,nav.main a")) return;   // 原本的功能照舊
      if (sel && sel.el.isContentEditable && sel.el.contains(e.target)) return;
      const d = findTarget(e.target);
      if (d) { e.preventDefault(); e.stopPropagation(); select(d); } else clearSel();
    }, true);
    document.addEventListener("keydown", e => {
      if (!sel || !sel.el.isContentEditable) return;
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sel.el.blur(); }
      if (e.key === "Escape") { sel.el.textContent = sel.el.dataset.orig; sel.el.contentEditable = "false"; clearSel(); }
    });
    document.addEventListener("focusout", e => { if (sel && e.target === sel.el && sel.el.isContentEditable) { commitText(sel); renderTb(); } });
    $$(".viewer-photo, .gallery-image").forEach(img => img.addEventListener("error", () => { img.alt = "看不到這張照片：請確認雲端硬碟分享設成「知道連結的人可檢視」"; }));

    markEditable();

    $("#plays")?.addEventListener("click", e => { if (e.target.closest("[data-gallery-step],.gallery-dot")) setTimeout(stBadges, 0); });

    // 從審核清單點「到這一關」：捲到該關並顯示那張照片
    const qs = new URLSearchParams(location.search), goPlay = +qs.get("play");
    if (goPlay) { const c = cards()[goPlay - 1]; if (c) { showPhoto(c, (+qs.get("ph") || 1) - 1); stBadges(); setTimeout(() => c.scrollIntoView({ block: "center" }), 300); } }

    // 用原本相簿的箭頭或圓點換照片時，選取的照片編號跟著更新
    $("#plays")?.addEventListener("click", e => {
      if (!e.target.closest("[data-gallery-step],.gallery-dot") || !sel || sel.kind !== "photo") return;
      const card = e.target.closest(".play"); if (cards()[sel.idx] !== card) return;
      setTimeout(() => { sel.ph = photoIndexOf(card); sel.label = `第 ${sel.idx + 1} 關・照片 ${sel.ph + 1}`; renderTb(); }, 0);
    });

    // ----- 重新載入後，回到剛剛的位置並重新選取 -----
    try {
      const r = JSON.parse(sessionStorage.getItem(RESTORE) || "null"); sessionStorage.removeItem(RESTORE);
      if (r) {
        const d = r.desc || {}, card = d.idx != null ? cards()[d.idx] : null;
        (r.open || []).forEach(i => { const c = cards()[i]; if (c && $(".detail", c)?.hidden) $(".more", c)?.click(); });
        if (card && (d.kind === "step" || d.open) && $(".detail", card)?.hidden) $(".more", card)?.click();
        Object.entries(r.views || {}).forEach(([i, v]) => { const c = cards()[+i]; if (c) showPhoto(c, v); });
        if (card && d.kind === "photo") showPhoto(card, d.ph);
        let target = null;
        if (d.kind === "play" && card) target = { kind: "play", idx: d.idx, el: card, label: `第 ${d.idx + 1} 關` };
        else if (d.kind === "photo" && card) target = { kind: "photo", idx: d.idx, ph: d.ph, sort: !!d.sort, el: $(".im", card), label: `第 ${d.idx + 1} 關・照片 ${d.ph + 1}` };
        else if (d.kind === "step" && card) { const li = $$(".detail ol li", card)[d.s]; if (li) target = { kind: "step", idx: d.idx, s: d.s, el: li, label: `第 ${d.idx + 1} 關・步驟 ${d.s + 1}` }; }
        else if (d.kind === "cover") target = { kind: "cover", el: $(".frame"), label: "教具封面照片" };
        scrollTo(0, r.y || 0);
        if (target) { sel = target; target.el.classList.add("ed-sel"); renderTb(); }
      }
    } catch { /* */ }
  }

  window.SmartFunEdit = { statusKey, ready: Promise.resolve(), Store, Ui, parsePhoto, parsePhotos, initHome, initItemEditor, initMap, initReview, initHistory, esc, drive: Drive, productOf, playsOf, pushUndo, passedDrafts };
})();
