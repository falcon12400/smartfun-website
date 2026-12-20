// 關卡留言區（2026-12-20，使用者 #3857）：每個關卡卡片下方可留言，存在 Firebase smartfunComments/<關卡代碼>/<留言>。
// 只有管理員（白名單）讀寫。排程腳本 _tools/scan_comments.py 會掃「待處理」的留言，通知網站 Claude → Codex → agy。
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const eqId = new URLSearchParams(location.search).get("id");
  const pad = n => String(n).padStart(2, "0");
  let data = {}, started = false;
  const C = () => window.SmartFunCloud;
  const key = i => `${eqId}-${pad(i + 1)}`;
  const when = t => { const d = new Date(t); return `${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`; };

  function box(i, card) {
    const k = key(i), list = Object.entries(data[k] || {}).sort((a, b) => a[1].t - b[1].t);
    const open = list.filter(([, c]) => c.status !== "done").length;
    const el = document.createElement("div"); el.className = "ed-cm"; el.dataset.k = k;
    const wasOpen = card.dataset.cmOpen === "1";
    el.innerHTML = `<button type="button" class="ed-cm-t">💬 留言（${list.length}${open ? `，${open} 則待處理` : ""}）${wasOpen ? "▲" : "▼"}</button>
      <div class="ed-cm-b" ${wasOpen ? "" : "hidden"}>
        ${list.map(([id, c]) => `<div class="ed-cm-i${c.status === "done" ? " done" : ""}"><small>${esc(c.who || "")}・${when(c.t)}${c.status === "done" ? "・✅ 已處理" : ""}</small><p>${esc(c.msg)}</p>${c.reply ? `<p class="ed-cm-r">↳ ${esc(c.reply)}</p>` : ""}<button type="button" data-done="${id}">${c.status === "done" ? "改回待處理" : "✅ 標為已處理"}</button></div>`).join("") || "<small>還沒有留言。</small>"}
        <textarea rows="2" maxlength="800" placeholder="寫下這一關要修改或確認的事（會通知處理的對話）"></textarea>
        <button type="button" class="ed-cm-send">送出留言</button>
      </div>`;
    const body = el.querySelector(".ed-cm-b"), t = el.querySelector(".ed-cm-t");
    el.addEventListener("click", e => e.stopPropagation());
    el.addEventListener("pointerdown", e => e.stopPropagation());
    t.onclick = () => { body.hidden = !body.hidden; card.dataset.cmOpen = body.hidden ? "0" : "1"; t.textContent = t.textContent.replace(/[▲▼]$/, body.hidden ? "▼" : "▲"); };
    el.querySelector(".ed-cm-send").onclick = async () => {
      const ta = el.querySelector("textarea"), msg = ta.value.trim(); if (!msg) return;
      const c = C(), { ref, push, set } = c.api;
      try {
        const name = card.querySelector("h3")?.textContent || "";
        await set(push(ref(c.db, `smartfunComments/${k}`)), { msg, who: (c.user?.email || "").split("@")[0], t: Date.now(), name, eq: eqId, status: "open" });
        ta.value = ""; card.dataset.cmOpen = "1";
      } catch (e) { alert("留言送出失敗：" + (e.message || e)); }
    };
    el.querySelectorAll("[data-done]").forEach(b => b.onclick = async () => {
      const c = C(), id = b.dataset.done, cur = data[k]?.[id]?.status;
      try { await c.api.update(c.api.ref(c.db, `smartfunComments/${k}/${id}`), { status: cur === "done" ? "open" : "done" }); } catch (e) { alert("更新失敗：" + (e.message || e)); }
    });
    return el;
  }

  function draw() {
    document.querySelectorAll("#plays > .play").forEach((card, i) => {
      const old = card.querySelector(":scope > .ed-cm");
      if (old && old.dataset.k === key(i) && !old.dataset.stale) return;
      old?.remove(); card.appendChild(box(i, card));
    });
  }
  function redraw() { document.querySelectorAll(".ed-cm").forEach(e => { e.dataset.stale = "1"; }); draw(); }

  async function start() {
    if (started || !eqId) return; const c = C(); if (!c || c.state !== "admin" || !c.api?.onValue) return; started = true;
    c.api.onValue(c.api.query ? c.api.query(c.api.ref(c.db, "smartfunComments"), c.api.orderByKey(), c.api.startAt(eqId + "-"), c.api.endAt(eqId + "-\uf8ff")) : c.api.ref(c.db, "smartfunComments"), s => { data = s.val() || {}; redraw(); }, () => {});
    new MutationObserver(() => { clearTimeout(start.t); start.t = setTimeout(draw, 60); }).observe(document.getElementById("plays"), { childList: true });
  }
  const tick = setInterval(() => { start(); if (started) clearInterval(tick); }, 700);
})();
