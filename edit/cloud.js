// 編輯測試版 ↔ Firebase 資料庫（smartfunTest/）。
// - 不登入也能「從資料庫載入」（資料庫的 smartfunTest 本來就公開可讀）。
// - 用 Google 登入、且帳號在 smartfunAdmins 白名單裡，修改會自動存到資料庫（equipment／activities）。
// - 照片仍是雲端硬碟連結，資料庫只存連結文字。正式網站 /g/ 不受影響（/test/ 會顯示資料庫內容）。
(() => {
  const SDK = "https://www.gstatic.com/firebasejs/13.4.0/";
  const E = () => window.SmartFunEdit;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pad = n => String(n).padStart(2, "0");
  const clean = v => {                                  // 資料庫不收 undefined；空陣列會被省略
    if (Array.isArray(v)) return v.map(clean).filter(x => x !== undefined);
    if (v && typeof v === "object") { const o = {}; for (const [k, x] of Object.entries(v)) { const c = clean(x); if (c !== undefined) o[k] = c; } return o; }
    return v === undefined ? undefined : v;
  };

  const C = {
    state: "off",            // off | connecting | ready | admin | noadmin | error
    user: null, msg: "", lastSync: null, remote: { equipment: {}, activities: {} },
    lastPushed: {}, timer: null, busy: false, api: null,

    async init() {
      const cfg = window.SMARTFUN_FIREBASE_CONFIG;
      if (!cfg?.databaseURL) { this.state = "off"; return this.render(); }
      this.state = "connecting"; this.render();
      try {
        const [app, auth, dbm] = await Promise.all([import(SDK + "firebase-app.js"), import(SDK + "firebase-auth.js"), import(SDK + "firebase-database.js")]);
        this.api = { ...app, ...auth, ...dbm };
        this.app = app.initializeApp(cfg, "smartfun-edit");
        this.auth = auth.getAuth(this.app); this.db = dbm.getDatabase(this.app);
        await this.loadRemote();
        auth.onAuthStateChanged(this.auth, u => this.onUser(u));
        if (this.state === "connecting") this.state = "ready";
      } catch (e) { this.state = "error"; this.msg = "連線失敗：" + (e.message || e); }
      this.render();
    },

    async loadRemote() {
      const { get, ref } = this.api;
      const snap = await Promise.race([get(ref(this.db, "smartfunTest")), new Promise((_, rej) => setTimeout(() => rej(new Error("讀取逾時")), 9000))]);
      const v = snap.val() || {};
      this.remote = { equipment: v.equipment || {}, activities: v.activities || {} };
    },

    async onUser(u) {
      this.user = u; this.msg = "";
      if (!u) { this.state = "ready"; return this.render(); }
      try {
        const { get, ref } = this.api;
        const ok = (await get(ref(this.db, `smartfunAdmins/${u.uid}`))).val() === true;
        this.state = ok ? "admin" : "noadmin";
        if (ok) {
          this.render(); this.changed(true);
          const local = PRODUCTS.reduce((t, p) => t + E().playsOf(p.id).length, 0), remote = Object.keys(this.remote.activities).length;
          if (local !== remote) E().Ui.toast(`資料庫有 ${remote} 個關卡、這裡有 ${local} 個；要同步請按「⋯」→「全部儲存到資料庫」`);
        }
      } catch (e) { this.state = "noadmin"; this.msg = e.message || String(e); }
      this.render();
    },

    // ---------- 登入／登出 ----------
    async login() {
      if (!this.api) return;
      const { GoogleAuthProvider, signInWithPopup, signInWithRedirect } = this.api;
      const provider = new GoogleAuthProvider();
      try { await signInWithPopup(this.auth, provider); }
      catch (e) {
        const code = e.code || "";
        if (code === "auth/popup-blocked" || code === "auth/operation-not-supported-in-this-environment") return signInWithRedirect(this.auth, provider);
        if (code === "auth/popup-closed-by-user" || code === "auth/cancelled-popup-request") return;
        this.msg = code === "auth/unauthorized-domain" ? "這個網址還沒加入 Firebase 的「已授權網域」（Authentication → 設定 → 已授權網域，加入 falcon12400.github.io）"
          : code === "auth/operation-not-allowed" ? "Firebase 的 Google 登入還沒啟用（Authentication → Sign-in method → Google）"
          : "登入失敗：" + (e.message || code);
        this.state = this.user ? this.state : "ready"; this.render(); E().Ui.toast(this.msg);
      }
    },
    async logout() { await this.api.signOut(this.auth); },

    // ---------- 本機資料 → 資料庫 ----------
    buildPush(id) {
      const p = E().productOf(id), plays = E().playsOf(id), order = PRODUCTS.findIndex(x => x.id === id);
      const upd = {};
      upd[`equipment/${id}`] = clean({
        id, name: p.name, tagline: p.tagline, desc: p.desc, age: p.age, cat: p.cat, skills: p.skills, star: p.star,
        image: p.cover || (typeof p.image === "string" ? p.image : undefined),
        photos: Array.isArray(p.photos) ? p.photos : undefined, safety: Array.isArray(p.safety) ? p.safety : undefined,
        active: true, order: order < 0 ? 9999 : order,
      });
      const keep = new Set();
      plays.forEach((pl, i) => { const key = `${id}-${pad(i + 1)}`; keep.add(key); const { photo, ...rest } = pl; upd[`activities/${key}`] = clean({ ...rest, photos: pl.photos || (photo ? [photo] : []), equipmentId: id, order: i, active: true }); });
      Object.entries(this.remote.activities).forEach(([k, a]) => { if (a?.equipmentId === id && !keep.has(k)) upd[`activities/${k}`] = null; });   // 刪掉的關卡也要從資料庫移除
      return upd;
    },
    sig(id) { return JSON.stringify([E().productOf(id), E().playsOf(id)]); },
    changed(now) {
      if (this.state !== "admin") return;
      clearTimeout(this.timer); this.timer = setTimeout(() => this.pushDirty(), now ? 100 : 1400);
    },
    async pushDirty(all) {
      if (this.state !== "admin" || this.busy) return;
      const S = E().Store.data;
      const ids = all ? PRODUCTS.map(p => p.id) : [...new Set([...Object.keys(S.products), ...Object.keys(S.plays), ...Object.keys(this.lastPushed)])];
      const todo = ids.filter(id => PRODUCTS.some(p => p.id === id) && this.sig(id) !== this.lastPushed[id]);
      if (!todo.length) { if (all) E().Ui.toast("資料庫已經是最新的"); return; }
      this.busy = true; this.render();
      try {
        const { update, ref } = this.api, upd = {};
        for (const id of todo) Object.assign(upd, this.buildPush(id));
        await update(ref(this.db, "smartfunTest"), upd);
        await this.loadRemote();
        todo.forEach(id => { this.lastPushed[id] = this.sig(id); });
        this.lastSync = new Date(); this.msg = "";
        if (all) E().Ui.toast(`已把 ${todo.length} 個器材存到資料庫`);
      } catch (e) { this.msg = /PERMISSION_DENIED/i.test(e.message || "") ? "沒有寫入權限（帳號不在 smartfunAdmins 白名單）" : "儲存到資料庫失敗：" + (e.message || e); E().Ui.toast(this.msg); }
      this.busy = false; this.render();
    },

    // ---------- 資料庫 → 本機（不用登入）----------
    async pull() {
      try { await this.loadRemote(); } catch (e) { return E().Ui.toast("讀取資料庫失敗：" + (e.message || e)); }
      const eq = this.remote.equipment, acts = this.remote.activities, S = E().Store.data;
      const n = Object.keys(eq).length;
      if (!n) return E().Ui.toast("資料庫裡還沒有器材資料");
      E().pushUndo();
      Object.entries(eq).forEach(([id, e]) => {
        if (!PRODUCTS.some(p => p.id === id)) return;
        const patch = {}; ["name", "tagline", "desc", "age", "cat", "skills", "photos", "safety", "star"].forEach(k => { if (e[k] !== undefined) patch[k] = e[k]; });
        if (e.image) patch.cover = e.image;
        S.products[id] = patch;
        const list = Object.entries(acts).filter(([, a]) => a && a.equipmentId === id).sort((a, b) => (a[1].order ?? 9999) - (b[1].order ?? 9999))
          .map(([, a]) => { const { equipmentId, order, active, ...pl } = a; return { type: "", age: [], limit: [], skills: [], props: [], steps: [], photos: [], ...pl }; });
        S.plays[id] = list;
        this.lastPushed[id] = null;
      });
      E().Store.save();
      PRODUCTS.forEach(p => { this.lastPushed[p.id] = null; });
      location.reload();
    },

    // ---------- 頂端細條的小元件 ----------
    render() {
      const chip = $("#ed-cloud"); if (!chip) return;
      const t = this.lastSync ? this.lastSync.toLocaleTimeString("zh-TW", { hour: "2-digit", minute: "2-digit" }) : "";
      const map = {
        off: ["☁ 未設定資料庫", "off"], connecting: ["☁ 連線中…", "wait"], ready: ["☁ 登入並連上資料庫", "cta"],
        admin: [this.busy ? "☁ 儲存中…" : `☁ 已連上・自動儲存${t ? " " + t : ""}`, "ok"], noadmin: ["☁ 已登入・沒有寫入權限", "warn"], error: ["☁ 連線失敗", "warn"],
      };
      const [text, cls] = map[this.state] || map.off;
      chip.className = "ed-cloud " + cls; chip.textContent = text;
      chip.onclick = e => { e.stopPropagation(); if (this.state === "ready") this.login(); else if (this.state === "error") this.init(); else { const m = $("#ed-menu"); if (m) m.hidden = !m.hidden; } };
      const menu = $("#ed-menu"); if (!menu) return;
      menu.querySelectorAll(".ed-cm").forEach(x => x.remove());
      const items = [];
      if (this.state === "admin") items.push(["全部儲存到資料庫", () => this.pushDirty(true)]);
      if (this.api && this.state !== "off" && this.state !== "error") items.push(["從資料庫載入（覆蓋這台的修改）", () => { if (confirm("用資料庫的內容覆蓋這台裝置的修改？（可以按「復原」救回）")) this.pull(); }]);
      if (this.user) items.push([`登出 ${this.user.email || ""}`, () => this.logout()]);
      menu.insertAdjacentHTML("afterbegin", items.map((x, i) => `<button type="button" class="ed-cm" data-ci="${i}">${esc(x[0])}</button>`).join("")
        + (this.state === "noadmin" ? `<div class="ed-cm ed-uid">${esc(this.user?.email || "")}<br>這個帳號還沒有後台權限。請把下面這串代碼交給管理員加入白名單：<br><b id="ed-uid-v">${esc(this.user?.uid || "")}</b></div>` : "")
        + (this.msg && this.state !== "admin" ? `<div class="ed-cm ed-uid err">${esc(this.msg)}</div>` : ""));
      menu.querySelectorAll("[data-ci]").forEach(b => b.onclick = () => { menu.hidden = true; items[+b.dataset.ci][1](); });
    },
  };

  window.SmartFunCloud = C;
  document.addEventListener("DOMContentLoaded", () => C.init());
})();
