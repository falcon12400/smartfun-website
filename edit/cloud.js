// 編輯測試版 ↔ Firebase 資料庫（smartfunTest/）。
// - 一定要用 Google 登入、且帳號在 smartfunAdmins 白名單裡才能看與修改（沒登入只看到登入畫面）。
// - 全部帳號共用同一份資料（smartfunTest/）；本機不留資料：每次開頁面都從資料庫載入，修改會自動存回資料庫。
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
    lastPushed: {}, timer: null, busy: false, again: false, api: null, started: false, gateP: null, gateRes: null, lastFolder: "{}",

    // 登入並載入資料庫後才放行；沒登入／不在白名單就一直顯示登入畫面
    gate() {
      if (!this.gateP) { this.gateP = new Promise(res => { this.gateRes = res; }); this.init(); }
      return this.gateP;
    },
    pending() { return !!this.timer || this.busy; },
    async flush() {
      clearTimeout(this.timer); this.timer = null;
      while (this.busy) await new Promise(r => setTimeout(r, 80));
      if (this.state !== "admin") return false;
      return this.pushDirty();
    },

    async init() {
      if (this.started) return; this.started = true;
      if (!this.hooked) {
        this.hooked = true; this.log("開啟頁面 " + location.pathname);
        window.addEventListener("online", () => this.log("網路恢復")); window.addEventListener("offline", () => this.log("網路中斷"));
        document.addEventListener("visibilitychange", () => this.log("分頁 " + document.visibilityState));
        window.addEventListener("error", e => this.log("JS錯誤 " + e.message)); window.addEventListener("unhandledrejection", e => this.log("未處理錯誤 " + (e.reason && e.reason.message || e.reason)));
      }
      const cfg = window.SMARTFUN_FIREBASE_CONFIG;
      if (!cfg?.databaseURL) { this.state = "off"; this.msg = "還沒設定資料庫，無法編輯"; return this.render(); }
      this.state = "connecting"; this.render();
      try {
        const [app, auth, dbm] = await Promise.all([import(SDK + "firebase-app.js"), import(SDK + "firebase-auth.js"), import(SDK + "firebase-database.js")]);
        this.api = { ...app, ...auth, ...dbm };
        this.app = app.initializeApp(cfg, "smartfun-edit");
        this.auth = auth.getAuth(this.app); this.db = dbm.getDatabase(this.app);
        try { await auth.setPersistence(this.auth, auth.browserLocalPersistence); } catch { /* 用預設（也是長期保留登入） */ }   // 登入狀態長期保留在這台裝置
        auth.onAuthStateChanged(this.auth, u => this.onUser(u));   // 狀態維持「連線中」直到瀏覽器回報有沒有登入，避免先閃出登入畫面
      } catch (e) { this.state = "error"; this.msg = "連線失敗：" + (e.message || e); }
      this.render();
    },

    async loadRemote() {
      const { get, ref } = this.api;
      const snap = await Promise.race([get(ref(this.db, "smartfunTest")), new Promise((_, rej) => setTimeout(() => rej(new Error("讀取逾時")), 20000))]);
      const v = snap.val() || {};
      this.remote = { equipment: v.equipment || {}, activities: v.activities || {}, folderMap: v.folderMap || {}, photoMarks: v.photoMarks || {}, photoNotes: v.photoNotes || {}, photoStatus: v.photoStatus || {}, noteQuick: Object.values(v.noteQuick || {}), coverList: v.coverList || {}, photoRedo: v.photoRedo || {}, photoCandidate: v.photoCandidate || {}, photoPrev: v.photoPrev || {}, redoSettings: v.redoSettings || {}, seeded: v.seeded === true };
    },

    // 資料庫內容 → 編輯資料（記憶體內）
    applyRemote() {
      const eq = this.remote.equipment, acts = this.remote.activities, S = E().Store.data;
      S.products = {}; S.plays = {}; S.folderMap = { ...this.remote.folderMap }; S.photoMarks = { ...this.remote.photoMarks }; S.photoNotes = { ...this.remote.photoNotes }; S.photoStatus = { ...this.remote.photoStatus }; S.noteQuick = [...this.remote.noteQuick]; S.coverList = this.remote.coverList; S.photoRedo = { ...this.remote.photoRedo }; S.redoSettings = { ...this.remote.redoSettings }; S.photoCandidate = { ...this.remote.photoCandidate }; S.photoPrev = { ...this.remote.photoPrev };
      // 資料庫有、程式內建清單（catalog.js）沒有的器材：自動補進清單，新增器材不必再改程式（2026-12-19，使用者 #3798）
      try { Object.entries(eq).filter(([id, e]) => e && e.name && !PRODUCTS.some(p => p.id === id)).sort((a, b) => (a[1].order ?? 9999) - (b[1].order ?? 9999))
        .forEach(([id, e]) => PRODUCTS.push({ id, name: e.name, cat: e.cat || "精細操控", skills: e.skills || [], age: e.age || "", desc: e.desc || "", ...(e.draft !== undefined ? { draft: e.draft } : {}), ...(e.image ? { image: e.image } : {}) })); } catch (_) { /* 補不進去就維持原樣 */ }
      Object.entries(eq).forEach(([id, e]) => {
        const base = PRODUCTS.find(p => p.id === id); if (!base || !e) return;
        const patch = {}; ["name", "tagline", "desc", "age", "cat", "skills", "photos", "safety", "star", "draft"].forEach(k => { if (e[k] !== undefined) patch[k] = e[k]; });
        if (e.image && e.image !== base.image) patch.cover = e.image;
        S.products[id] = patch;
        const list = Object.entries(acts).filter(([, a]) => a && a.equipmentId === id).sort((a, b) => (a[1].order ?? 9999) - (b[1].order ?? 9999))
          .map(([, a]) => { const { equipmentId, order, active, ...pl } = a; return { type: "", age: [], limit: [], skills: [], props: [], steps: [], photos: [], ...pl }; });
        if (list.length) S.plays[id] = list;   // 資料庫沒有關卡時沿用網站原本內容（避免玩法消失）
      });
      this.lastFolder = JSON.stringify(S.folderMap); this.lastMarks = { ...S.photoMarks }; this.lastNotes = { ...S.photoNotes }; this.lastStatus = { ...S.photoStatus }; this.lastQuick = JSON.stringify(S.noteQuick); this.lastRedo = JSON.stringify(S.photoRedo); this.lastSettings = JSON.stringify(S.redoSettings);
      PRODUCTS.forEach(p => { this.lastPushed[p.id] = this.sig(p.id); });
    },

    async onUser(u) {
      this.user = u; this.msg = ""; this.log(u ? "登入狀態：已登入 " + (u.email || u.uid) : "登入狀態：未登入");
      if (!u) {
        if (this.hadUser && !this.manualOut) {   // 不是按登出卻變成沒登入：記下當時狀況，方便找原因
          const info = new Date().toLocaleString("zh-TW", { hour12: false }) + "｜網路" + (navigator.onLine ? "正常" : "中斷") + "｜分頁" + document.visibilityState + "｜" + (navigator.userAgent.match(/(Line|FBAN|Instagram|wv|Safari|Chrome|Firefox)[^ ]*/g) || []).slice(0, 3).join(" ");
          try { localStorage.setItem("sfLastForcedLogout", info); } catch {}
          this.msg = "登入狀態被瀏覽器或系統清除了（不是你按的登出），請重新登入。 " + info;
        }
        this.hadUser = false; this.manualOut = false; this.state = "ready"; return this.render();
      }
      this.hadUser = true;
      this.state = "connecting"; this.render();
      try {
        const { get, ref } = this.api;
        // 三件事同時讀（白名單、資料庫內容、原始照片代碼），比一件一件等快
        const [adm, , orig] = await Promise.all([get(ref(this.db, `smartfunAdmins/${u.uid}`)), this.loadRemote(), get(ref(this.db, "smartfunPrivate")).catch(() => null)]);
        if (adm.val() !== true) { this.state = "noadmin"; return this.render(); }
        this.applyRemote(); this.originals = orig?.val()?.driveOriginals || {}; this.originalFolders = orig?.val()?.driveOriginalFolders || {};   // 原始照片代碼（只有管理員讀得到）
        this.state = "admin"; this.render();
        if (this.gateRes) { this.gateRes(); this.gateRes = null; }
      } catch (e) { this.log("讀取資料庫失敗 " + (e.message || e)); this.state = "error"; this.msg = "讀取資料庫失敗（網路慢或中斷，不是權限問題）：" + (e.message || String(e)) + "。請按重試。"; this.render(); }   // 讀取失敗不能說成沒權限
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
    async loginPw(email, pw, register) {
      if (!this.api) return;
      if (!email || !pw) { this.msg = "請輸入帳號（Email）和密碼"; return this.render(); }
      this.msg = ""; this.busyPw = true; this.render();
      try { await (register ? this.api.createUserWithEmailAndPassword : this.api.signInWithEmailAndPassword)(this.auth, email.trim(), pw); }
      catch (e) {
        const c = e.code || "";
        this.msg = c === "auth/email-already-in-use" ? "這個 Email 已經註冊過了，請直接按「登入」"
          : c === "auth/weak-password" ? "密碼太短，至少 6 個字"
          : c === "auth/invalid-email" ? "Email 格式不對"
          : /invalid-credential|wrong-password|user-not-found/.test(c) ? "帳號或密碼不對，或這個帳號還沒註冊（按「註冊新帳號」）"
          : c === "auth/operation-not-allowed" ? "Firebase 還沒啟用「電子郵件／密碼」登入（Authentication → Sign-in method → 電子郵件/密碼）"
          : c === "auth/too-many-requests" ? "試太多次了，請稍後再試" : "登入失敗：" + (e.message || c);
      }
      this.busyPw = false; if (this.state !== "admin") { this.state = this.user ? this.state : "ready"; this.render(); }
    },
    // ---------- 紀錄與回報問題 ----------
    logs: [],
    log(m) {
      const t = new Date(), hh = pad(t.getHours()) + ":" + pad(t.getMinutes()) + ":" + pad(t.getSeconds());
      this.logs.push(hh + " " + String(m).slice(0, 200)); if (this.logs.length > 80) this.logs.shift();
      try { localStorage.setItem("sfLog", JSON.stringify({ at: Date.now(), logs: this.logs })); } catch {}
    },
    reportOpen() {
      let el = $("#ed-report"); if (el) el.remove();
      el = document.createElement("div"); el.id = "ed-report";
      el.innerHTML = `<div class="ed-rbox"><h3>回報問題給管理員</h3><p>請簡單描述發生什麼事（例如：按了哪裡、突然被登出）。系統會一併送出操作紀錄，不含密碼。</p>
        <textarea id="ed-r-msg" rows="4" maxlength="800" placeholder="發生了什麼事？"></textarea>
        <div class="ed-rb"><button type="button" id="ed-r-send">送出回報</button><button type="button" id="ed-r-x" class="alt">取消</button></div><p id="ed-r-st"></p></div>`;
      document.body.appendChild(el);
      $("#ed-r-x", el).onclick = () => el.remove();
      $("#ed-r-send", el).onclick = async () => {
        const b = $("#ed-r-send", el), st = $("#ed-r-st", el), msg = $("#ed-r-msg", el).value.trim();
        if (!msg) { st.textContent = "請先描述問題"; return; }
        b.disabled = true; st.textContent = "送出中…";
        let prev = ""; try { prev = JSON.stringify(JSON.parse(localStorage.getItem("sfLog") || "{}").logs || []); } catch {}
        const body = { t: new Date().toISOString(), msg: msg.slice(0, 800), who: (this.user?.email || "未登入").slice(0, 80), uid: (this.user?.uid || "").slice(0, 40), state: String(this.state), page: location.pathname + location.search, ua: navigator.userAgent.slice(0, 250),
          net: navigator.onLine ? "online" : "offline", vis: document.visibilityState, forced: (() => { try { return localStorage.getItem("sfLastForcedLogout") || ""; } catch { return ""; } })().slice(0, 300), log: this.logs.join("\n").slice(0, 5000), prevLog: prev.slice(0, 3000) };
        try {
          const r = await fetch(window.SMARTFUN_FIREBASE_CONFIG.databaseURL.replace(/\/$/, "") + "/smartfunReports.json", { method: "POST", body: JSON.stringify(body) });
          if (!r.ok) throw new Error("HTTP " + r.status);
          st.textContent = "✅ 已送出，謝謝！管理員會看到。"; setTimeout(() => el.remove(), 1800);
        } catch (e) { b.disabled = false; st.textContent = "送出失敗：" + (e.message || e) + "（可再試一次）"; }
      };
    },

    async logout() { this.log("手動登出"); this.manualOut = true; await this.api.signOut(this.auth); },

    // ---------- 本機資料 → 資料庫 ----------
    buildPush(id) {
      const p = E().productOf(id), plays = E().playsOf(id), order = PRODUCTS.findIndex(x => x.id === id);
      const upd = {};
      upd[`equipment/${id}`] = clean({
        id, name: p.name, tagline: p.tagline, desc: p.desc, age: p.age, cat: p.cat, skills: p.skills, star: p.star, draft: p.draft === true ? true : (p.draft === false ? false : undefined),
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
    // ---------- 編輯紀錄：誰、什麼時候、改了什麼（smartfunHistory，只有登入者看得到）----------
    async logHistory(items) {
      const list = (Array.isArray(items) ? items : [items]).filter(Boolean).map(x => typeof x === "string" ? { msg: x } : x); if (!list.length || !this.api || !this.user) return;
      try {
        const { ref, push, set } = this.api, who = (this.user.email || this.user.uid || "").split("@")[0];
        await Promise.all(list.map(({ msg, kind, eq, act }) => set(push(ref(this.db, "smartfunHistory")), { t: Date.now(), who, uid: this.user.uid, msg: String(msg).slice(0, 300), kind: kind || "edit", ...(eq ? { eq } : {}), ...(act ? { act } : {}) })));
      } catch (e) { this.log("寫入編輯紀錄失敗 " + (e.message || e)); }   // 紀錄失敗不影響儲存
    },
    // 照片代碼（statusKey）→ 所在關卡，讓紀錄能依器材／關卡篩選
    ownerOf(key) {
      const keyOf = E().statusKey;
      for (const [k, a] of Object.entries(this.remote.activities || {})) if (Object.values(a?.photos || {}).some(u => keyOf(u) === key)) return { act: k, eq: a.equipmentId || k.replace(/-\d+$/, "") };
      return {};
    },
    summarize(upd, extra) {
      const out = [], R = this.remote;
      Object.entries(upd).forEach(([k, v]) => {
        const m = k.match(/^(activities|equipment)\/([^/]+)$/); if (!m) return;
        const old = R[m[1]][m[2]];
        if (JSON.stringify(old ?? null) === JSON.stringify(v ?? null)) return;
        const label = v?.name || old?.name || m[2], isEq = m[1] === "equipment", kind = isEq ? "器材" : "關卡";
        const eq = isEq ? m[2] : (v?.equipmentId || old?.equipmentId || m[2].replace(/-\d+$/, ""));
        out.push({ kind: "edit", eq, ...(isEq ? {} : { act: m[2] }), msg: v == null ? `刪除${kind}「${label}」` : old ? `修改${kind}「${label}」${v.draft === false && old.draft !== false ? "，已公開" : ""}` : `新增${kind}「${label}」` });
      });
      (extra || []).forEach(x => out.push(x));
      return out;
    },
    async pushDirty(all) {
      if (this.state !== "admin") return false;
      if (this.busy) { this.again = true; return false; }
      this.timer = null;
      const S = E().Store.data;
      const ids = all ? PRODUCTS.map(p => p.id) : [...new Set([...Object.keys(S.products), ...Object.keys(S.plays), ...Object.keys(this.lastPushed)])];
      const todo = ids.filter(id => PRODUCTS.some(p => p.id === id) && this.sig(id) !== this.lastPushed[id]);
      const fm = JSON.stringify(S.folderMap || {}), fmDirty = fm !== this.lastFolder;
      const pm = S.photoMarks || {}, lm = this.lastMarks || {}, mkKeys = [...new Set([...Object.keys(pm), ...Object.keys(lm)])].filter(k => pm[k] !== lm[k]);
      const pn = S.photoNotes || {}, ln = this.lastNotes || {}, ntKeys = [...new Set([...Object.keys(pn), ...Object.keys(ln)])].filter(k => pn[k] !== ln[k]);
      const ps = S.photoStatus || {}, ls = this.lastStatus || {}, stKeys = [...new Set([...Object.keys(ps), ...Object.keys(ls)])].filter(k => ps[k] !== ls[k]);
      const nq = JSON.stringify(S.noteQuick || []), nqDirty = nq !== (this.lastQuick || "[]");
      const pr = S.photoRedo || {}, lr = JSON.parse(this.lastRedo || "{}"), rdKeys = [...new Set([...Object.keys(pr), ...Object.keys(lr)])].filter(k => JSON.stringify(pr[k]) !== JSON.stringify(lr[k]));
      const rs = JSON.stringify(S.redoSettings || {}), rsDirty = rs !== (this.lastSettings || "{}");
      if (!todo.length && !rdKeys.length && !rsDirty && !nqDirty && !fmDirty && !mkKeys.length && !ntKeys.length && !stKeys.length) { if (all) E().Ui.toast("資料庫已經是最新的"); return true; }
      this.busy = true; this.render(); let ok = true;
      try {
        const { update, ref } = this.api, upd = {};
        for (const id of todo) Object.assign(upd, this.buildPush(id));
        if (fmDirty) upd.folderMap = Object.keys(S.folderMap || {}).length ? clean(S.folderMap) : null;
        mkKeys.forEach(k => { upd[`photoMarks/${k}`] = pm[k] || null; });
        ntKeys.forEach(k => { upd[`photoNotes/${k}`] = pn[k] || null; });   // 照片重生說明：逐張寫入   // 照片星星/隱藏：逐張寫入，多人同時標記不會互相覆蓋
        stKeys.forEach(k => { upd[`photoStatus/${k}`] = ps[k] || null; });   // 照片狀態：逐張寫入
        rdKeys.forEach(k => { upd[`photoRedo/${k}`] = pr[k] || null; });   // 重生選項：逐張寫入
        if (rsDirty) upd.redoSettings = Object.keys(S.redoSettings || {}).length ? S.redoSettings : null;
        if (nqDirty) upd.noteQuick = S.noteQuick?.length ? S.noteQuick : null;
        const stName = v => ({ done: "完成", review: "待審核", redo: "重繪" }[v] || "清除");
        const perKey = (keys, kind, text) => keys.length > 6 ? [{ kind, msg: `${text.replace("{n}", keys.length)}` }] : keys.map(k => ({ kind, ...this.ownerOf(k), msg: text.replace("{n}", 1).replace("{v}", stName(ps[k])) }));
        const hist = this.summarize(upd, [
          ...perKey(mkKeys, "photo", "標記 {n} 張照片（星星／隱藏）"), ...perKey(ntKeys, "photo", "修改 {n} 則重生說明"),
          ...stKeys.length > 6 ? [{ kind: "photo", msg: `變更 ${stKeys.length} 張照片的審核狀態` }] : stKeys.map(k => ({ kind: ps[k] === "redo" ? "redo" : "photo", ...this.ownerOf(k), msg: `照片狀態改為「${stName(ps[k])}」` })),
          ...perKey(rdKeys, "redo", "調整 {n} 張照片的重生選項"),
          ...(rsDirty ? [{ kind: "system", msg: "修改重生設定" }] : []), ...(fmDirty ? [{ kind: "system", msg: "修改雲端資料夾對照" }] : [])]);
        await update(ref(this.db, "smartfunTest"), upd);
        this.logHistory(hist);
        await this.loadRemote();
        todo.forEach(id => { this.lastPushed[id] = this.sig(id); }); this.lastFolder = fm; this.lastMarks = { ...pm }; this.lastNotes = { ...pn }; this.lastStatus = { ...ps }; this.lastQuick = nq; this.lastRedo = JSON.stringify(pr); this.lastSettings = rs;
        this.lastSync = new Date(); this.msg = "";
        if (all) E().Ui.toast(`已把 ${todo.length} 個器材存到資料庫`);
      } catch (e) { this.msg = /PERMISSION_DENIED/i.test(e.message || "") ? "沒有寫入權限（帳號不在 smartfunAdmins 白名單）" : "儲存到資料庫失敗：" + (e.message || e); E().Ui.toast(this.msg); ok = false; }
      this.busy = false; this.render();
      if (ok && this.again) { this.again = false; return this.pushDirty(); }
      return ok;
    },

    // ---------- 三圖對照的決定：採用新版／保留舊版／再重繪／還原舊版 ----------
    // photoCandidate/<舊鍵> = { new, aid, by, at, qa }；photoPrev/<新代碼> = { old:<舊鍵>, src:<舊照片原字串>, aid, at }
    // <舊鍵>＝statusKey：雲端照片是檔案代碼，相對路徑舊照片是 x_…。按下時重讀資料庫，一次 update 寫完。
    async decidePhoto(action, key, newId, note = "", opts = {}) {
      if (this.state !== "admin") throw new Error("尚未登入");
      if ((this.pending() && !(await this.flush())) || this.busy) throw new Error("還有修改在儲存中，請稍等再按一次");
      this.busy = true; this.render();
      try {
        await this.loadRemote();
        const R = this.remote, keyOf = E().statusKey, upd = {};
        const swap = (from, to) => {
          const hits = [];
          Object.entries(R.activities).forEach(([k, a]) => {
            const ph = Object.values(a?.photos || {});
            if (!ph.some(u => keyOf(u) === from)) return;
            hits.push({ aid: k, src: ph.find(u => keyOf(u) === from) });
            upd[`activities/${k}/photos`] = [...new Set(ph.map(u => keyOf(u) === from ? to : u))];
          });
          if (!hits.length) throw new Error("資料庫裡的關卡已經找不到這張照片（可能被換掉或刪除），沒有改任何東西。請重新整理再看");
          return hits;
        };
        const clearOld = () => { ["photoNotes", "photoRedo", "photoMarks"].forEach(p => { upd[`${p}/${key}`] = null; }); };
        if (action === "restore") {
          const prev = R.photoPrev[newId];
          if (!prev?.src || prev.old !== key) throw new Error("找不到這張的舊版紀錄，請重新整理再看");
          swap(newId, prev.src);
          upd[`photoStatus/${key}`] = "done"; upd[`photoStatus/${newId}`] = null; upd[`photoPrev/${newId}`] = null;
        } else {
          const cand = R.photoCandidate[key];
          if (!cand || cand.new !== newId) throw new Error("這張的候選新版已經變了，請重新整理再看");
          upd[`photoCandidate/${key}`] = null;
          clearOld();
          if (action === "adopt") {
            const hits = swap(key, `https://drive.google.com/thumbnail?id=${newId}&sz=w1600`);
            const hit = hits.find(h => h.aid === cand.aid) || hits[0];
            upd[`photoStatus/${key}`] = null; upd[`photoStatus/${newId}`] = "done";
            upd[`photoPrev/${newId}`] = { old: key, src: hit.src, aid: hit.aid, at: Date.now() };
          } else if (action === "keep") {
            upd[`photoStatus/${key}`] = "done";
            const reasons = Array.isArray(opts?.reasons) ? opts.reasons.map(s => String(s || "").trim()).filter(Boolean) : [];
            const cleanNote = String(note || "").trim().slice(0, 1000);
            const oldNote = String(R.photoNotes?.[key] || "").trim().slice(0, 1000);
            const logId = `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
            upd[`photoKeepLog/${logId}`] = {
              key,
              newId,
              aid: cand.aid || "",
              eq: (cand.aid || "").split("-")[0] || "",
              at: Date.now(),
              ...(reasons.length ? { reasons } : {}),
              ...(cleanNote ? { note: cleanNote } : {}),
              ...(oldNote ? { oldNote } : {}),
              ...(cand.qa?.summary ? { qaSummary: String(cand.qa.summary).slice(0, 500) } : {}),
            };
          } else if (action === "redo") {
            upd[`photoStatus/${key}`] = "redo";
            if (note) upd[`photoNotes/${key}`] = note;
            if (Object.keys(opts).length) upd[`photoRedo/${key}`] = opts;
          } else throw new Error("未知的動作 " + action);
        }
        await this.api.update(this.api.ref(this.db, "smartfunTest"), upd);
        this.log(`照片決定 ${action} ${key} ${newId}`);
        const keepWhy = action === "keep" ? [...(Array.isArray(opts?.reasons) ? opts.reasons : []), String(note || "").trim()].filter(Boolean).join("；") : "";
        const histMsg = `照片審核：${{ adopt: "採用新版", keep: "保留舊版", redo: "再重繪", restore: "還原舊版" }[action] || action}${keepWhy ? `（${keepWhy}）` : ""}`;
        this.logHistory({ kind: action === "redo" ? "redo" : "photo", ...this.ownerOf(key), msg: histMsg.slice(0, 300) });
        await this.loadRemote(); this.applyRemote(); this.lastSync = new Date();
      } finally { this.busy = false; this.render(); }
    },

    // ---------- 初始化：把網站原本（程式裡）的內容整批寫進資料庫，並開啟「正式網站讀資料庫」----------
    async seedAll() {
      if (this.state !== "admin" || this.busy) return;
      if (!confirm("用網站原本的內容覆蓋資料庫裡所有器材與關卡，並讓正式網站改讀資料庫？\n（資料庫現有的修改會被覆蓋，通常只在第一次上線時做一次）")) return;
      const S = E().Store.data; S.products = {}; S.plays = {};
      const upd = {}; PRODUCTS.forEach(p => Object.assign(upd, this.buildPush(p.id)));
      upd.seeded = true; upd.seededAt = new Date().toISOString();
      this.busy = true; this.render();
      try {
        await this.api.update(this.api.ref(this.db, "smartfunTest"), upd);
        await this.loadRemote(); this.applyRemote(); this.lastSync = new Date();
        E().Ui.toast("已初始化資料庫，正式網站現在讀資料庫"); setTimeout(() => location.reload(), 900);
      } catch (e) { E().Ui.toast("初始化失敗：" + (e.message || e)); }
      this.busy = false; this.render();
    },

    // ---------- 頂端細條的小元件 ----------
    gateUi() {
      let g = $("#ed-gate");
      if (this.state === "admin") { g?.remove(); return; }
      if (!g) { g = document.createElement("div"); g.id = "ed-gate"; document.body.appendChild(g); }
      const s = this.state, busy = s === "connecting";
      const body = s === "noadmin" ? `<p>${esc(this.user?.email || "")} 這個帳號還沒有編輯權限。<br>請把下面這串代碼交給管理員加入白名單，或換一個帳號登入：</p><p><b>${esc(this.user?.uid || "")}</b></p><button type="button" id="ed-g-out">換帳號登入</button>`
        : s === "error" ? `<p>${esc(this.msg)}</p><button type="button" id="ed-g-go">重試</button>`
        : s === "off" ? `<p>${esc(this.msg)}</p>`
        : busy ? "<p>確認登入狀態中…</p>" : `${this.msg ? `<p style="color:#b3401f;font-size:13px">${esc(this.msg)}</p>` : ""}<p>編輯前請先登入（帳號需在管理員名單內），所有人看到的是同一份資料。</p><form id="ed-g-form" autocomplete="on"><input id="ed-g-mail" type="email" name="username" autocomplete="username" placeholder="帳號（Email）" value="${esc(this.lastMail || "")}"><input id="ed-g-pw" type="password" name="password" autocomplete="current-password" placeholder="密碼"><button type="submit" ${this.busyPw ? "disabled" : ""}>${this.busyPw ? "處理中…" : "登入"}</button><button type="button" id="ed-g-reg" class="alt" ${this.busyPw ? "disabled" : ""}>註冊新帳號</button><button type="button" id="ed-g-rst" class="alt" ${this.busyPw ? "disabled" : ""}>寄信設定／重設密碼（Google 帳號也可用）</button></form><button type="button" id="ed-g-go" class="alt">改用 Google 登入</button>${this.msg ? `<p class="err">${esc(this.msg)}</p>` : ""}`;
      g.innerHTML = `<div class="ed-gbox"><h2>✏️ 教具編輯</h2>${body}<p><button type="button" id="ed-g-rep" class="ed-rlink">遇到問題？回報給管理員</button></p></div>`;
      const rp = $("#ed-g-rep", g); if (rp) rp.onclick = () => this.reportOpen();
      const go = $("#ed-g-go", g); if (go) go.onclick = () => (this.state === "error" ? (this.user ? this.onUser(this.user) : (this.started = false, this.init())) : this.login());
      const fm = $("#ed-g-form", g);
      if (fm) fm.onsubmit = e => { e.preventDefault(); this.lastMail = $("#ed-g-mail", g).value; this.loginPw(this.lastMail, $("#ed-g-pw", g).value); };
      const reg = $("#ed-g-reg", g);
      if (reg) reg.onclick = () => { this.lastMail = $("#ed-g-mail", g).value; this.loginPw(this.lastMail, $("#ed-g-pw", g).value, true); };
      const rst = $("#ed-g-rst", g);
      if (rst) rst.onclick = async () => {
        const mail = ($("#ed-g-mail", g).value || "").trim(); this.lastMail = mail;
        if (!mail) { this.msg = "請先在上面輸入你的 Email，再按這顆"; return this.render(); }
        try { await this.api.sendPasswordResetEmail(this.auth, mail); this.msg = "✅ 已寄出，請到信箱點連結設定密碼（也看看垃圾信件匣），設好後回來用密碼登入"; this.render(); }
        catch (e) { this.msg = e.code === "auth/invalid-email" ? "Email 格式不對" : "寄信失敗：" + (e.message || e.code); this.render(); }
      };
      const out = $("#ed-g-out", g); if (out) out.onclick = async () => { await this.logout(); this.login(); };
    },
    render() {
      this.gateUi();
      const chip = $("#ed-cloud"); if (!chip) return;
      const t = this.lastSync ? this.lastSync.toLocaleTimeString("zh-TW", { hour: "2-digit", minute: "2-digit" }) : "";
      const map = {
        off: ["☁ 未設定資料庫", "off"], connecting: ["☁ 連線中…", "wait"], ready: ["☁ 登入並連上資料庫", "cta"],
        admin: [this.busy ? "☁ 儲存中…" : `☁ 已連上・自動儲存${t ? " " + t : ""}`, "ok"], noadmin: ["☁ 已登入・沒有寫入權限", "warn"], error: ["☁ 連線失敗", "warn"],
      };
      const [text, cls] = map[this.state] || map.off;
      chip.className = "ed-cloud " + cls; chip.textContent = text;
      chip.onclick = e => { e.stopPropagation(); if (this.state === "ready") this.login(); else if (this.state === "error") (this.user ? this.onUser(this.user) : this.init()); else { const m = $("#ed-menu"); if (m) m.hidden = !m.hidden; } };
      const menu = $("#ed-menu"); if (!menu) return;
      menu.querySelectorAll(".ed-cm").forEach(x => x.remove());
      const items = [];
      if (this.state === "admin") items.push(["全部儲存到資料庫", () => this.pushDirty(true)]);
      if (this.state === "admin") items.push([this.remote.seeded ? "重新初始化（用網站原本內容覆蓋）" : "⚠ 初始化資料庫並讓正式網站改讀資料庫", () => this.seedAll()]);
      items.push(["🛟 回報問題給管理員", () => this.reportOpen()]);
      if (this.user) items.push([`登出 ${this.user.email || ""}`, () => this.logout()]);
      menu.insertAdjacentHTML("afterbegin", items.map((x, i) => `<button type="button" class="ed-cm" data-ci="${i}">${esc(x[0])}</button>`).join("")
        + (this.state === "noadmin" ? `<div class="ed-cm ed-uid">${esc(this.user?.email || "")}<br>這個帳號還沒有後台權限。請把下面這串代碼交給管理員加入白名單：<br><b id="ed-uid-v">${esc(this.user?.uid || "")}</b></div>` : "")
        + (this.msg && this.state !== "admin" ? `<div class="ed-cm ed-uid err">${esc(this.msg)}</div>` : ""));
      menu.querySelectorAll("[data-ci]").forEach(b => b.onclick = () => { menu.hidden = true; items[+b.dataset.ci][1](); });
    },
  };

  window.SmartFunCloud = C;
  window.addEventListener("beforeunload", e => { if (C.pending()) { e.preventDefault(); e.returnValue = ""; } });
})();
