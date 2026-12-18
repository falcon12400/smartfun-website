// 正式網站：從資料庫（smartfunTest/，公開可讀）取得「教具編輯」頁修改過的內容，蓋在程式內建的內容上。
// - 資料庫還沒初始化（seeded 不是 true）、讀取失敗或超過 4 秒：維持程式內建內容，網站照常顯示。
// - 標記為草稿（draft: true）的關卡不顯示；在編輯頁按「公開這一關」才會出現。
// - 頁面要在 SmartFunLive.ready 之後才畫（catalog.js／plays.js 要先載入）。
(() => {
  const cfg = window.SMARTFUN_FIREBASE_CONFIG;
  const apply = v => {
    if (!v || v.seeded !== true) return;
    const eq = v.equipment || {}, acts = v.activities || {};
    // 資料庫有、程式內建清單（catalog.js）沒有的器材：自動補進清單，新增器材不必再改程式（2026-12-19，使用者 #3798）
    try { Object.entries(eq).filter(([id, e]) => e && e.name && !PRODUCTS.some(p => p.id === id)).sort((a, b) => (a[1].order ?? 9999) - (b[1].order ?? 9999))
      .forEach(([id, e]) => PRODUCTS.push({ id, name: e.name, cat: e.cat || "精細操控", skills: e.skills || [], age: e.age || "", desc: e.desc || "", ...(e.draft !== undefined ? { draft: e.draft } : {}), ...(e.image ? { image: e.image } : {}) })); } catch (_) { /* 補不進去就維持原樣 */ }
    PRODUCTS.forEach(p => {
      const e = eq[p.id]; if (!e) return;
      ["name", "tagline", "desc", "age", "cat", "skills", "photos", "safety", "star", "draft"].forEach(k => { if (e[k] !== undefined) p[k] = e[k]; });
      if (e.image && e.image !== p.image) p.image = e.image;
      const list = Object.values(acts).filter(a => a && a.equipmentId === p.id).sort((a, b) => (a.order ?? 9999) - (b.order ?? 9999))
        .map(a => { const { equipmentId, order, active, ...pl } = a; return { type: "", age: [], limit: [], skills: [], props: [], steps: [], photos: [], ...pl }; });
      if (list.length) PLAYS[p.id] = list;
    });
  };
  const load = async () => {
    if (!cfg?.databaseURL || typeof PRODUCTS === "undefined") return;
    const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 4000);
    try { const r = await fetch(cfg.databaseURL + "/smartfunTest.json", { signal: ctl.signal }); if (r.ok) apply(await r.json()); }
    catch { /* 讀不到就用內建內容 */ }
    clearTimeout(t);
    for (let i = PRODUCTS.length - 1; i >= 0; i--) if (PRODUCTS[i].draft === true) PRODUCTS.splice(i, 1);   // 草稿器材（尚未公開）不顯示；編輯頁按「公開這個器材」才出現
    if (typeof PLAYS !== "undefined") Object.keys(PLAYS).forEach(k => { PLAYS[k] = (PLAYS[k] || []).filter(pl => !pl.draft); });   // 草稿關卡（尚未公開）不顯示
  };
  window.SmartFunLive = { ready: load() };
})();
