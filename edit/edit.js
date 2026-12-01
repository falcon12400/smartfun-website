// 編輯測試版：教具與關卡內容都可以直接點著改。
// 重要：這裡沒有連資料庫。所有修改只存在這台裝置的瀏覽器（localStorage），不會改到正式網站；
// 照片不上傳，只記「Google 雲端硬碟分享連結」，圖片檔仍在 Google 雲端硬碟裡。
(() => {
  const KEY = "smartfunEditTest.v1";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const clone = o => JSON.parse(JSON.stringify(o));
  const $ = (s, r = document) => r.querySelector(s);

  // ───────── 儲存層 ─────────
  const Store = {
    data: { products: {}, plays: {}, updatedAt: null },
    undo: [],
    load() {
      try { const d = JSON.parse(localStorage.getItem(KEY) || "null"); if (d && d.products && d.plays) this.data = d; } catch { /* 瀏覽器不給存也能用，只是不會留住 */ }
    },
    save() {
      this.data.updatedAt = new Date().toISOString();
      try { localStorage.setItem(KEY, JSON.stringify(this.data)); } catch { /* ignore */ }
      Ui.status();
    },
    snapshot() { this.undo.push(JSON.stringify(this.data)); if (this.undo.length > 30) this.undo.shift(); },
    undoOne() { const s = this.undo.pop(); if (!s) return false; this.data = JSON.parse(s); this.save(); return true; },
    resetAll() { this.snapshot(); this.data = { products: {}, plays: {}, updatedAt: null }; try { localStorage.removeItem(KEY); } catch { /* */ } },
    exportJson() { return JSON.stringify({ app: "smartfun-edit-test", version: 1, ...this.data }, null, 2); },
    importJson(text) {
      const d = JSON.parse(text);
      if (!d || typeof d !== "object" || !d.products || !d.plays) throw new Error("格式不對：需要 products 與 plays");
      this.snapshot(); this.data = { products: d.products, plays: d.plays, updatedAt: null }; this.save();
    },
  };

  // ───────── Google 雲端硬碟連結 → 可顯示的圖片網址 ─────────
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

  // ───────── 資料取得（預設資料＋本機修改）─────────
  const baseProduct = id => PRODUCTS.find(p => p.id === id);
  const playsOf = id => {
    const o = Store.data.plays[id];
    if (o) return o;
    return (typeof PLAYS !== "undefined" && PLAYS[id] || []).map(pl => {
      const c = clone(pl);
      c.photos = c.photos?.length ? c.photos : (c.photo ? [c.photo] : []);
      delete c.photo;
      return c;
    });
  };
  const ensurePlays = id => { if (!Store.data.plays[id]) Store.data.plays[id] = playsOf(id); return Store.data.plays[id]; };
  const productOf = id => ({ ...clone(baseProduct(id) || {}), ...(Store.data.products[id] || {}) });
  const setProduct = (id, patch) => { Store.data.products[id] = { ...(Store.data.products[id] || {}), ...patch }; Store.save(); };

  // 套用到首頁：名稱、說明、封面、分類、玩法數
  function applyOverlay() {
    PRODUCTS.forEach(p => {
      const o = Store.data.products[p.id]; if (o) { Object.assign(p, o); if (o.cover) p.image = o.cover; }
      if (Store.data.plays[p.id]) PLAYS[p.id] = Store.data.plays[p.id].map(x => ({ ...x }));
    });
  }

  // ───────── 共用 UI ─────────
  const Ui = {
    toastTimer: null,
    status() {
      const el = $("#ed-status"); if (!el) return;
      const t = Store.data.updatedAt ? new Date(Store.data.updatedAt).toLocaleTimeString("zh-TW", { hour: "2-digit", minute: "2-digit" }) : "";
      el.textContent = t ? `已存在本機 ${t}` : "尚未修改";
    },
    toast(msg, undoable) {
      let el = $("#ed-toast");
      if (!el) { el = document.createElement("div"); el.id = "ed-toast"; document.body.appendChild(el); }
      el.innerHTML = `<span>${esc(msg)}</span>${undoable ? '<button type="button" id="ed-undo-now">復原</button>' : ""}`;
      el.classList.add("show");
      clearTimeout(this.toastTimer); this.toastTimer = setTimeout(() => el.classList.remove("show"), 4200);
      if (undoable) $("#ed-undo-now").onclick = () => { if (Store.undoOne()) { el.classList.remove("show"); window.EditPage?.render(); } };
    },
    download(name, text) {
      const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "application/json" })); a.download = name; document.body.appendChild(a); a.click(); a.remove();
    },
    bar(onChange) {
      const bar = $("#ed-bar"); if (!bar) return;
      bar.innerHTML = `<span class="ed-note">✏️ 編輯測試版・沒有連資料庫，修改只存在這台裝置</span><span id="ed-status" class="ed-st"></span>
        <span class="ed-btns"><button type="button" id="ed-undo">↩ 復原</button><button type="button" id="ed-export">匯出 JSON</button><button type="button" id="ed-import">匯入</button><button type="button" id="ed-reset" class="warn">全部重設</button></span>
        <input type="file" id="ed-file" accept="application/json,.json" hidden>`;
      $("#ed-undo").onclick = () => { if (Store.undoOne()) { onChange(); Ui.toast("已復原上一步"); } else Ui.toast("沒有可復原的步驟"); };
      $("#ed-export").onclick = () => { Ui.download(`smartfun-edit-test-${new Date().toISOString().slice(0, 10)}.json`, Store.exportJson()); Ui.toast("已匯出 JSON（內容含 Drive 連結與文字）"); };
      $("#ed-import").onclick = () => $("#ed-file").click();
      $("#ed-file").onchange = async e => { const f = e.target.files[0]; if (!f) return; try { Store.importJson(await f.text()); onChange(); Ui.toast("已匯入"); } catch (err) { Ui.toast("匯入失敗：" + err.message); } e.target.value = ""; };
      $("#ed-reset").onclick = () => { if (confirm("把所有教具與關卡的修改都清掉、回到原本內容？（可以按「復原」救回）")) { Store.resetAll(); onChange(); Ui.toast("已全部重設", true); } };
      Ui.status();
    },
  };

  // ───────── 小元件 ─────────
  const grow = el => { el.style.height = "auto"; el.style.height = el.scrollHeight + 2 + "px"; };
  const chips = (arr, name, label) => `<div class="ed-chips" data-chips="${name}"><span class="ed-lbl">${esc(label)}</span>${(arr || []).map((t, i) => `<span class="ed-chip">${esc(t)}<button type="button" data-chip-del="${i}" aria-label="刪除 ${esc(t)}">×</button></span>`).join("")}<input type="text" data-chip-add="${name}" placeholder="＋ 新增，按 Enter" enterkeyhint="done"></div>`;
  const photoStrip = (photos, key, base) => `<div class="ed-photos" data-photos="${key}">${(photos || []).map((src, i) => `<figure class="ed-ph"><img src="${esc(PHOTO(src, base))}" alt="照片 ${i + 1}" loading="lazy" data-ph-img><figcaption>
      <button type="button" data-ph-left="${i}" ${i === 0 ? "disabled" : ""} aria-label="往前移">◀</button><button type="button" data-ph-del="${i}" class="del" aria-label="刪除這張照片">刪除</button><button type="button" data-ph-right="${i}" ${i === photos.length - 1 ? "disabled" : ""} aria-label="往後移">▶</button></figcaption></figure>`).join("")}
    <div class="ed-ph add"><textarea rows="2" data-ph-new="${key}" placeholder="貼上 Google 雲端硬碟照片的分享連結（可一次貼多個）"></textarea><button type="button" data-ph-add="${key}">＋ 新增照片</button><small>照片不上傳：只記連結，檔案仍在雲端硬碟。要設成「知道連結的人可檢視」才看得到。</small></div></div>`;

  // ───────── 首頁（教具列表）─────────
  function initHome() {
    Store.load();
    applyOverlay();           // 必須在 initCatalog 之前：把本機修改套到教具與玩法資料
    Ui.bar(() => location.reload());
  }

  // ───────── 教具編輯頁 ─────────
  function initItem() {
    Store.load();
    const q = new URLSearchParams(location.search);
    const id = q.get("id"), cat = q.get("cat") || "全部";
    if (!baseProduct(id)) { $("#ed-root").innerHTML = `<p class="ed-empty">找不到這個教具。<a href="index.html">回編輯首頁</a></p>`; return; }
    const root = $("#ed-root");

    const render = () => {
      const p = productOf(id), plays = playsOf(id);
      document.title = `編輯：${p.name}｜聰明動 SMART FUN`;
      const gallery = Array.isArray(p.photos) ? p.photos : [];
      root.innerHTML = `
      <a class="ed-back" href="index.html?cat=${encodeURIComponent(cat)}#catalog">← 回編輯首頁</a>
      <section class="ed-prod">
        <div class="ed-cover"><img src="${esc(IMG({ ...p, image: p.cover || p.image }, "../"))}" alt="${esc(p.name)}" data-ph-img>
          <textarea rows="2" id="cover-new" placeholder="換封面：貼上 Google 雲端硬碟照片連結"></textarea><button type="button" id="cover-set">換封面</button>${Store.data.products[id]?.cover ? '<button type="button" id="cover-clear" class="ghost">還原封面</button>' : ""}</div>
        <div class="ed-fields">
          <label class="ed-f"><span>教具名稱</span><input id="p-name" value="${esc(p.name)}"></label>
          <label class="ed-f"><span>一句話介紹</span><input id="p-tagline" value="${esc(p.tagline || "")}" placeholder="（選填）"></label>
          <label class="ed-f"><span>說明</span><textarea id="p-desc" rows="3">${esc(p.desc || "")}</textarea></label>
          <div class="ed-row"><label class="ed-f"><span>適合年齡</span><input id="p-age" value="${esc(p.age || "")}"></label>
            <label class="ed-f"><span>分類</span><select id="p-cat">${CATS.map(c => `<option ${c === p.cat ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label></div>
          ${chips(p.skills, "p-skills", "訓練能力")}
          ${Array.isArray(baseProduct(id).photos) ? `<div class="ed-sub"><b>教具照片</b>${photoStrip(gallery, "prod", "../")}</div>` : ""}
          ${Array.isArray(p.safety) ? `<div class="ed-sub"><b>安全提醒</b>${listEditor(p.safety, "p-safety")}</div>` : ""}
        </div>
      </section>
      <section class="ed-plays">
        <div class="ed-ph-head"><h2>玩法／關卡 <small>${plays.length} 個</small></h2><button type="button" id="play-add" class="ed-primary">＋ 新增關卡</button></div>
        ${plays.map((pl, i) => playCard(pl, i, plays.length)).join("") || '<p class="ed-empty">這個教具還沒有關卡，按「新增關卡」開始。</p>'}
      </section>`;
      root.querySelectorAll("textarea").forEach(t => { grow(t); t.addEventListener("input", () => grow(t)); });
      Ui.bar(render);
      bind(p);
    };
    window.EditPage = { render };

    const listEditor = (arr, name) => `<ol class="ed-list" data-list="${name}">${arr.map((t, i) => `<li><textarea rows="1" data-list-item="${i}">${esc(t)}</textarea><span class="ed-ls"><button type="button" data-list-up="${i}" ${i === 0 ? "disabled" : ""} aria-label="上移">↑</button><button type="button" data-list-down="${i}" ${i === arr.length - 1 ? "disabled" : ""} aria-label="下移">↓</button><button type="button" data-list-del="${i}" class="del" aria-label="刪除這一條">×</button></span></li>`).join("")}</ol><button type="button" class="ed-mini" data-list-add="${name}">＋ 新增一條</button>`;

    const playCard = (pl, i, n) => `<article class="ed-play" data-play="${i}">
      <header><span class="ed-no">第 ${i + 1} 關</span><input class="ed-pname" data-pf="name" value="${esc(pl.name)}" aria-label="關卡名稱">
        <span class="ed-ls"><button type="button" data-play-up="${i}" ${i === 0 ? "disabled" : ""} aria-label="關卡上移">↑</button><button type="button" data-play-down="${i}" ${i === n - 1 ? "disabled" : ""} aria-label="關卡下移">↓</button><button type="button" data-play-dup="${i}" aria-label="複製關卡">複製</button><button type="button" data-play-del="${i}" class="del" aria-label="刪除關卡">刪除</button></span></header>
      ${photoStrip(pl.photos || [], "play-" + i, "../")}
      <label class="ed-f"><span>簡介</span><textarea rows="2" data-pf="intro">${esc(pl.intro || "")}</textarea></label>
      <div class="ed-sub"><b>步驟</b>${listEditor(pl.steps || [], "steps-" + i)}</div>
      <label class="ed-f"><span>安全提醒</span><textarea rows="2" data-pf="safety">${esc(pl.safety || "")}</textarea></label>
      <div class="ed-row"><label class="ed-f"><span>比較簡單的做法</span><textarea rows="2" data-pf="easier">${esc(pl.easier || "")}</textarea></label>
        <label class="ed-f"><span>比較難的做法</span><textarea rows="2" data-pf="harder">${esc(pl.harder || "")}</textarea></label></div>
      ${chips(pl.skills, "skills-" + i, "訓練能力")}${chips(pl.props, "props-" + i, "需要準備")}${chips(pl.limit, "limit-" + i, "注意條件")}
    </article>`;

    // 通用：把「路徑」對到實際陣列／欄位
    const arrFor = (key) => {
      let m;
      if (key === "prod") { const p = Store.data.products[id] ||= {}; if (!Array.isArray(p.photos)) p.photos = clone(productOf(id).photos || []); return p.photos; }
      if ((m = key.match(/^play-(\d+)$/))) { const pl = ensurePlays(id)[+m[1]]; return pl.photos ||= []; }
      if ((m = key.match(/^steps-(\d+)$/))) { const pl = ensurePlays(id)[+m[1]]; return pl.steps ||= []; }
      if ((m = key.match(/^(skills|props|limit)-(\d+)$/))) { const pl = ensurePlays(id)[+m[2]]; return pl[m[1]] ||= []; }
      if (key === "p-skills") { const p = Store.data.products[id] ||= {}; if (!Array.isArray(p.skills)) p.skills = clone(productOf(id).skills || []); return p.skills; }
      if (key === "p-safety") { const p = Store.data.products[id] ||= {}; if (!Array.isArray(p.safety)) p.safety = clone(productOf(id).safety || []); return p.safety; }
      return null;
    };
    const mutate = fn => { Store.snapshot(); fn(); Store.save(); };

    function bind(p) {
      // 教具欄位
      const bindField = (sel, key) => { const el = $(sel, root); el?.addEventListener("change", () => setProduct(id, { [key]: el.value.trim() })); };
      [["#p-name", "name"], ["#p-tagline", "tagline"], ["#p-desc", "desc"], ["#p-age", "age"], ["#p-cat", "cat"]].forEach(([s, k]) => {
        const el = $(s, root); if (!el) return;
        el.addEventListener("focus", () => Store.snapshot());
        el.addEventListener("change", () => { setProduct(id, { [k]: el.value.trim() }); });
      });
      // 封面
      $("#cover-set", root)?.addEventListener("click", () => {
        const r = parsePhotos($("#cover-new", root).value).filter(Boolean)[0];
        if (!r || r.error) return Ui.toast(r?.error || "請先貼上照片連結");
        mutate(() => { Store.data.products[id] = { ...(Store.data.products[id] || {}), cover: r.src }; }); render(); Ui.toast("已換封面", true);
      });
      $("#cover-clear", root)?.addEventListener("click", () => { mutate(() => { delete Store.data.products[id].cover; }); render(); Ui.toast("已還原封面", true); });

      // 關卡欄位（名稱、簡介、安全、難易）
      root.querySelectorAll("[data-play] [data-pf]").forEach(el => {
        const idx = +el.closest("[data-play]").dataset.play, f = el.dataset.pf;
        el.addEventListener("focus", () => Store.snapshot());
        el.addEventListener("change", () => { ensurePlays(id)[idx][f] = el.value.trim(); Store.save(); const no = el.closest("[data-play]").querySelector(".ed-no"); if (no) no.textContent = `第 ${idx + 1} 關`; });
      });
      // 步驟／安全提醒清單
      root.querySelectorAll("[data-list-item]").forEach(el => {
        const key = el.closest("[data-list]").dataset.list, i = +el.dataset.listItem;
        el.addEventListener("focus", () => Store.snapshot());
        el.addEventListener("change", () => { arrFor(key)[i] = el.value.trim(); Store.save(); });
      });
      root.querySelectorAll("[data-list-add]").forEach(b => b.addEventListener("click", () => { mutate(() => arrFor(b.dataset.listAdd).push("")); render(); const ol = $(`[data-list="${b.dataset.listAdd}"]`, root); ol?.querySelector("li:last-child textarea")?.focus(); }));
      root.querySelectorAll("[data-list-del]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-list]").dataset.list; mutate(() => arrFor(key).splice(+b.dataset.listDel, 1)); render(); Ui.toast("已刪除一條", true); }));
      const move = (arr, i, d) => { const j = i + d; if (j < 0 || j >= arr.length) return; [arr[i], arr[j]] = [arr[j], arr[i]]; };
      root.querySelectorAll("[data-list-up]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-list]").dataset.list; mutate(() => move(arrFor(key), +b.dataset.listUp, -1)); render(); }));
      root.querySelectorAll("[data-list-down]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-list]").dataset.list; mutate(() => move(arrFor(key), +b.dataset.listDown, 1)); render(); }));
      // 標籤
      root.querySelectorAll("[data-chip-add]").forEach(inp => inp.addEventListener("keydown", e => {
        if (e.key !== "Enter") return; e.preventDefault(); const v = inp.value.trim(); if (!v) return;
        const key = inp.dataset.chipAdd; mutate(() => arrFor(key).push(v)); render();
      }));
      root.querySelectorAll("[data-chip-del]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-chips]").dataset.chips; mutate(() => arrFor(key).splice(+b.dataset.chipDel, 1)); render(); Ui.toast("已刪除", true); }));
      // 照片
      root.querySelectorAll("[data-ph-add]").forEach(b => b.addEventListener("click", () => {
        const key = b.dataset.phAdd, box = b.closest(".ed-photos"), ta = box.querySelector("[data-ph-new]");
        const rs = parsePhotos(ta.value); if (!rs.length) return Ui.toast("請先貼上照片連結");
        const bad = rs.find(r => r.error); if (bad) return Ui.toast(bad.error);
        mutate(() => arrFor(key).push(...rs.map(r => r.src))); render(); Ui.toast(`已新增 ${rs.length} 張照片`, true);
      }));
      root.querySelectorAll("[data-ph-del]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-photos]").dataset.photos; mutate(() => arrFor(key).splice(+b.dataset.phDel, 1)); render(); Ui.toast("已刪除照片（雲端硬碟的檔案不受影響）", true); }));
      root.querySelectorAll("[data-ph-left]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-photos]").dataset.photos; mutate(() => move(arrFor(key), +b.dataset.phLeft, -1)); render(); }));
      root.querySelectorAll("[data-ph-right]").forEach(b => b.addEventListener("click", () => { const key = b.closest("[data-photos]").dataset.photos; mutate(() => move(arrFor(key), +b.dataset.phRight, 1)); render(); }));
      root.querySelectorAll("img[data-ph-img]").forEach(img => img.addEventListener("error", () => { if (!img.dataset.bad) { img.dataset.bad = 1; img.classList.add("broken"); img.alt = "看不到這張照片：請確認雲端硬碟分享設成「知道連結的人可檢視」"; } }));
      // 關卡增刪移
      $("#play-add", root)?.addEventListener("click", () => { mutate(() => ensurePlays(id).push({ name: "新關卡", photos: [], intro: "", steps: [""], safety: "", easier: "", harder: "", skills: [], props: [], limit: [] })); render(); const last = root.querySelector(".ed-play:last-of-type .ed-pname"); last?.focus(); last?.select(); });
      root.querySelectorAll("[data-play-del]").forEach(b => b.addEventListener("click", () => { const i = +b.dataset.playDel, pl = ensurePlays(id)[i]; if (!confirm(`刪除第 ${i + 1} 關「${pl.name}」？（可以按「復原」救回）`)) return; mutate(() => ensurePlays(id).splice(i, 1)); render(); Ui.toast("已刪除關卡", true); }));
      root.querySelectorAll("[data-play-dup]").forEach(b => b.addEventListener("click", () => { const i = +b.dataset.playDup; mutate(() => { const arr = ensurePlays(id), c = clone(arr[i]); c.name += "（複製）"; arr.splice(i + 1, 0, c); }); render(); Ui.toast("已複製關卡", true); }));
      root.querySelectorAll("[data-play-up]").forEach(b => b.addEventListener("click", () => { mutate(() => move(ensurePlays(id), +b.dataset.playUp, -1)); render(); }));
      root.querySelectorAll("[data-play-down]").forEach(b => b.addEventListener("click", () => { mutate(() => move(ensurePlays(id), +b.dataset.playDown, 1)); render(); }));
    }
    render();
  }

  window.SmartFunEdit = { Store, parsePhoto, parsePhotos, initHome, initItem, esc };
})();
