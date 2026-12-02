(() => {
  const SELF = document.currentScript && document.currentScript.src;   // 用來找旁邊的 qrcode.js
  const esc = value => String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

  window.initMobileNav = function initMobileNav(options = {}) {
    const toggle = document.querySelector(".sf-menu-toggle");
    if (!toggle || document.querySelector(".sf-mobile-nav")) return;

    const home = options.home || "index.html";
    const item = options.item || "item.html";
    const contact = options.contact || "contact.html";
    const products = typeof PRODUCTS === "undefined" ? [] : PRODUCTS;
    const categories = typeof CATS === "undefined" ? [...new Set(products.map(product => product.cat))] : CATS;
    const categoryHTML = categories.map(category => {
      const list = products.filter(product => product.cat === category);
      return `<details><summary>${esc(category)}<span class="sf-menu-count">${list.length}</span></summary><div class="sf-menu-products">
        <a class="sf-menu-all" href="${home}?cat=${encodeURIComponent(category)}#catalog">查看全部${esc(category)}教具</a>
        ${list.map(product => `<a href="${item}?id=${encodeURIComponent(product.id)}&cat=${encodeURIComponent(category)}">${esc(product.name)}</a>`).join("")}
      </div></details>`;
    }).join("");

    document.body.insertAdjacentHTML("beforeend", `<aside class="sf-mobile-nav" aria-hidden="true">
      <button class="sf-menu-backdrop" type="button" aria-label="關閉目錄"></button>
      <div class="sf-menu-drawer" id="sf-mobile-drawer" role="dialog" aria-modal="true" aria-label="網站目錄">
        <div class="sf-menu-head"><div><b>聰明動</b><small>SMART FUN</small></div><button class="sf-menu-close" type="button" aria-label="關閉目錄">×</button></div>
        <nav class="sf-menu-primary" aria-label="主要頁面"><a href="${home}">首頁</a><a href="${home}#catalog">全部教具</a><button class="sf-menu-share" type="button">🔗 分享本頁（QR Code）</button><a href="${contact}">聯絡我們</a></nav>
        <div class="sf-menu-label">依教具類別瀏覽</div><div class="sf-menu-cats">${categoryHTML}</div>
        <a class="sf-menu-note" href="https://line.me/ti/p/NvVe6gwYGX" target="_blank" rel="noopener">💬 加入 LINE 好友：教具洽詢、課程合作都可以聊</a>
      </div>
    </aside>`);

    const shell = document.querySelector(".sf-mobile-nav");
    const closeButtons = shell.querySelectorAll(".sf-menu-backdrop,.sf-menu-close");
    const open = () => {
      document.body.classList.add("sf-menu-open");
      toggle.setAttribute("aria-expanded", "true");
      toggle.setAttribute("aria-label", "關閉目錄");
      shell.setAttribute("aria-hidden", "false");
      shell.querySelector(".sf-menu-close").focus();
    };
    const close = () => {
      document.body.classList.remove("sf-menu-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", "開啟目錄");
      shell.setAttribute("aria-hidden", "true");
    };
    toggle.addEventListener("click", () => document.body.classList.contains("sf-menu-open") ? close() : open());
    closeButtons.forEach(button => button.addEventListener("click", close));
    shell.querySelectorAll("a").forEach(link => link.addEventListener("click", close));
    document.addEventListener("keydown", event => { if (event.key === "Escape") { close(); closeShare(); } });

    // ---- 分享本頁：顯示這個網頁的 QR Code ----
    const shareUrl = () => {   // 編輯頁分享出去的一律是對外的正式頁面
      const u = new URL(location.href); u.hash = "";
      if (u.pathname.includes("/edit/")) u.pathname = u.pathname.replace("/edit/map.html", "/g/index.html").replace("/edit/", "/g/");
      return u.href;
    };
    let shareEl = null;
    const closeShare = () => { if (shareEl) shareEl.hidden = true; };
    const loadQr = () => window.qrcode ? Promise.resolve() : new Promise((ok, no) => {
      const s = document.createElement("script"); s.src = SELF ? new URL("qrcode.js", SELF).href : "../assets/qrcode.js"; s.onload = ok; s.onerror = () => no(new Error("QR Code 程式載入失敗")); document.head.appendChild(s);
    });
    const qrSvg = text => {
      const q = window.qrcode(0, "M"); q.addData(text); q.make();
      const n = q.getModuleCount(), m = 3; let d = "";
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + m} ${r + m}h1v1h-1z`;
      return `<svg viewBox="0 0 ${n + m * 2} ${n + m * 2}" role="img" aria-label="本頁網址的 QR Code" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#fff"/><path d="${d}" fill="#2b2b2b"/></svg>`;
    };
    const openShare = async () => {
      close();
      const url = shareUrl();
      if (!shareEl) {
        shareEl = document.createElement("div"); shareEl.className = "sf-share"; shareEl.hidden = true;
        shareEl.innerHTML = `<button class="sf-share-bg" type="button" aria-label="關閉"></button><div class="sf-share-box" role="dialog" aria-modal="true" aria-label="分享本頁">
          <button class="sf-share-x" type="button" aria-label="關閉">×</button><h3>分享這個網頁</h3><p class="sf-share-t"></p><div class="sf-share-qr"></div><p class="sf-share-u"></p>
          <div class="sf-share-b"><button type="button" class="sf-share-copy">複製連結</button><button type="button" class="sf-share-sys" hidden>用其他 App 分享</button></div></div>`;
        document.body.appendChild(shareEl);
        shareEl.querySelector(".sf-share-bg").onclick = shareEl.querySelector(".sf-share-x").onclick = closeShare;
      }
      shareEl.querySelector(".sf-share-t").textContent = document.title.replace(/｜.*$/, "") || "聰明動 SMART FUN";
      shareEl.querySelector(".sf-share-u").textContent = url;
      const box = shareEl.querySelector(".sf-share-qr"); box.innerHTML = '<span class="sf-share-load">產生中…</span>';
      shareEl.hidden = false;
      const copy = shareEl.querySelector(".sf-share-copy");
      copy.onclick = async () => { try { await navigator.clipboard.writeText(url); copy.textContent = "已複製 ✓"; } catch { const r = document.createRange(); r.selectNodeContents(shareEl.querySelector(".sf-share-u")); const s = getSelection(); s.removeAllRanges(); s.addRange(r); copy.textContent = "請長按複製"; } setTimeout(() => copy.textContent = "複製連結", 2000); };
      const sys = shareEl.querySelector(".sf-share-sys"); sys.hidden = !navigator.share; sys.onclick = () => navigator.share({ title: document.title, url }).catch(() => {});
      try { await loadQr(); box.innerHTML = qrSvg(url); } catch (e) { box.innerHTML = '<span class="sf-share-load">' + esc(e.message) + "</span>"; }
    };
    shell.querySelector(".sf-menu-share").addEventListener("click", openShare);
  };
})();
