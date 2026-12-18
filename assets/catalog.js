// 聰明動教具資料（試作版：說明文字、年齡為示意，正式版由工作室提供）
// 之後新增教具：在下面陣列加一筆，圖片放到 assets/img/。
const CATS = ["平衡操控", "跨越跳躍", "鑽爬攀越", "推拉施力", "投擲擊打", "精細操控", "課程分享"];

const PRODUCTS = [
  { id: "rock", name: "聰明搖滾圈", cat: "平衡操控", skills: ["動態平衡", "核心穩定", "身體控制"], age: "3–6 歲", desc: "兩片半圓拱片加上五根條紋柱，可以排成拱橋、彩虹梯、搖椅、S 型小路和立柱關卡，一套就能玩好幾週。", star: true, image: "photos/rock/hero.jpg", parts: "拱片×2、六角柱×4、半圓柱×1",
    tagline: "一套拱片，變出一整個學期的遊戲",
    photos: ["rock/hero.jpg", "rock/a1.png", "rock/a3.png", "rock/a2.png", "rock/b1.png"],
    modesInfo: [
      { m: "ladder", name: "雙拱彩虹梯", desc: "拱片立起，橫桿相連", img: "rock/a1.png" },
      { m: "rocker", name: "倒放搖椅", desc: "凹面朝上，兩人對坐", img: "rock/a3.png" },
      { m: "s", name: "S 型小路", desc: "兩片平放，接成彎路", img: "rock/a2.png" },
      { m: "posts", name: "平放立柱", desc: "柱子插上，變成障礙", img: "rock/b1.png" } ],
    safety: ["使用前檢查拱片與柱子有沒有破損、柱子有沒有插緊。", "放在軟墊或平坦地面上，四周留 1.5 公尺空間。", "一次一位孩子在拱片上，老師站在側邊保護。", "收納時把柱子拔下，拱片平放疊好，不要壓重物。"],
    combo: { name: "30 分鐘教案組合", desc: "熱身＋鑽山洞＋彩虹梯，直接帶一堂課。", plays: [6, 3] } },
  { id: "p13", name: "動動平衡組", cat: "平衡操控", skills: ["平衡", "核心穩定"], age: "3–6 歲", desc: "底部是弧形、上方有 U 形凹槽的軟式模組，可以搖、可以讓球在凹槽裡滾，排起來就是一條平衡路線。" },
  { id: "p04", name: "半圓專注石", cat: "平衡操控", skills: ["靜態平衡", "專注力", "下肢控制"], age: "3–6 歲", desc: "一顆顆半圓條紋軟墊用粗繩串起來，可以排成踏點、踩著走，繩子還能拉著調整路線，練習專注與平衡。（內容待確認）", image: "img/p04.jpg" },
  { id: "p28", name: "半圓平衡橋", cat: "平衡操控", skills: ["靜態平衡", "專注力", "下肢控制"], age: "3–6 歲", desc: "半圓形的條紋長軟墊，平面朝下穩穩走，圓面朝下變成搖搖橋，練習專注與平衡。" },
  { id: "p29", name: "磁力棒", cat: "精細操控", draft: true, skills: ["手眼協調", "上肢控制", "專注力"], age: "3–6 歲", desc: "六角條紋泡棉磁力柱搭配磁力長棒與彩色洞洞球，可懸掛吸附、坐姿推拉、釣魚吸取與跪姿滾球吸接，訓練手眼協調與上肢控制。（內容待確認）" },
  { id: "p30", name: "軟式滾輪", cat: "平衡操控", draft: true, skills: ["核心穩定", "手眼協調", "合作協調"], age: "3–6 歲", desc: "大型中空厚壁霧面 EVA 軟式滾輪，可層層堆疊高塔、雙人協力拖行、坐姿定點平衡與雙環核心支撐。（內容待確認）" },
  { id: "p08", name: "翹翹板", cat: "平衡操控", skills: ["動態平衡", "重心轉移"], age: "3–6 歲", desc: "會左右搖擺的軟式翹翹板，練習站穩、蹲下、轉身。" },
  { id: "p17", name: "體能環", cat: "鑽爬攀越", skills: ["平衡", "組合創意"], age: "4–6 歲", desc: "兩端有環的軟式長條，可以一節節接成長長的路線，走、跳、跨都適合。" },
  { id: "p06", name: "瑪卡龍", cat: "推拉施力", skills: ["平衡", "跳躍"], age: "3–6 歲", desc: "像瑪卡龍一樣的圓形軟墊，可疊高、可排成踏石路線，也能當跳躍目標。" },
  { id: "p01", name: "U型槓片", cat: "鑽爬攀越", skills: ["平衡", "組合"], age: "3–6 歲", desc: "可插接組合的軟式槓片，搭配其他器材變化出不同高度。" },
  { id: "p12", name: "梯形錐", cat: "跨越跳躍", skills: ["下肢肌力", "協調"], age: "3–6 歲", desc: "一層層疊起來的軟式梯形錐，可以當標記、障礙或跨越關卡，也能拆開調整高度。" },
  { id: "p03", name: "聰明三明治", cat: "跨越跳躍", skills: ["跳躍", "滾翻"], age: "3–6 歲", desc: "斜坡與三角墊組合，做翻滾、爬坡、跳下的練習。" },
  { id: "p02", name: "六角訓練圈", cat: "跨越跳躍", skills: ["鑽爬", "身體意識"], age: "3–6 歲", desc: "立起來是山洞，躺下是跳格，可接立柱與底座組成關卡。" },
  { id: "p05", name: "瑜伽滾筒", cat: "鑽爬攀越", skills: ["鑽爬", "平衡"], age: "3–6 歲", desc: "中空的軟式滾輪，可以滾、可以鑽，也能排成踏點。" },
  { id: "p16", name: "軟式呼拉圈", cat: "跨越跳躍", skills: ["跳躍", "團體合作"], age: "3–6 歲", desc: "柔軟不傷手的呼拉圈，跳格子、鑽圈圈、團體遊戲都好用。" },
  { id: "p20", name: "魔術方塊", cat: "鑽爬攀越", skills: ["鑽爬", "空間概念", "組合創意"], age: "3–6 歲", desc: "正方形多層條紋軟墊中央挖出大圓洞，可以立起來排成穿越隧道、平放跳格子，也能堆疊組合各種體能關卡。" },
  { id: "p07", name: "板球拍", cat: "投擲擊打", skills: ["手眼協調", "揮擊"], age: "3–6 歲", desc: "軟式泡棉板球拍，拍面長、好打中，第一次揮擊練習也很安全。" },
  { id: "p18", name: "匹克球拍", cat: "投擲擊打", skills: ["手眼協調", "揮擊", "追視"], age: "4–6 歲", desc: "軟式泡棉匹克球拍，搭配洞洞球，輕巧好握，對打、顛球、打目標都適合。" },
  { id: "p11", name: "鎚球", cat: "投擲擊打", skills: ["手眼協調", "反應"], age: "3–6 歲", desc: "軟式槌子搭配球，推球、敲目標，練習瞄準與反應速度。" },
  { id: "p10", name: "數字磚", cat: "精細操控", skills: ["認知", "堆疊", "合作"], age: "3–6 歲", desc: "印有數字的軟磚，體能遊戲結合數數與順序。" },
  { id: "p19", name: "專注板", cat: "精細操控", skills: ["專注力", "手眼協調", "合作"], age: "3–6 歲", desc: "圓形軟板上有八角凹槽，可以放八角塊、托著球走，練習專注、穩定與兩人合作。" },
  { id: "p14", name: "活力熊掌", cat: "精細操控", skills: ["空間概念", "團體遊戲"], age: "2–6 歲", desc: "熊掌造型的軟墊，可以當踏點、島嶼或關卡標記，玩法無限。" },
  { id: "p21", name: "聰明小8", cat: "推拉施力", skills: ["手眼協調", "專注力", "合作"], age: "3–6 歲", desc: "8 字形雙環連體軟式泡棉環，可平放跳格、套圈、雙人牽環合作移動，也能做顏色配對與空間認知遊戲。" },
{ id: "p22", name: "安全軌道", cat: "鑽爬攀越", draft: true, skills: ["動態平衡", "手眼協調", "空間概念"], age: "3–6 歲", desc: "頂面帶有直線凹槽的斜角條紋軟式軌道，可排成平衡步道、插立呼拉圈變鑽爬山洞，或組合成十字軌道滾球推環。（內容待確認）", image: "img/p22.jpg" },
  { id: "p23", name: "安全階梯", cat: "課程分享", skills: ["下肢肌力", "平衡", "空間感"], age: "3–6 歲", desc: "黑色泡棉做成的多層階梯，高低層次分明，可以排成上下階、斜坡或高低步道，讓孩子練習踩穩、跨步與上下。", image: "img/p23.jpg" },
  { id: "p24", name: "感統磚", cat: "課程分享", skills: ["本體覺", "空間感", "手眼協調"], age: "3–6 歲", desc: "黑色泡棉方磚，每一面貼有紅底白字的數字貼紙，邊緣有凹槽，可以堆疊、搬運、踩踏，也能玩數字配對與順序遊戲。", image: "img/p24.jpg" },
{ id: "p25", name: "傳球架", cat: "投擲擊打", draft: true, skills: ["空間概念", "手眼協調", "平衡"], age: "3–6 歲", desc: "六角底座加條紋圓柱的立式器材，柱頂可再接六角框或圓框，可以排成踏點路線、傳球、套圈。（內容待確認）", image: "img/p25.jpg" },  { id: "p26", name: "健身滾輪", cat: "推拉施力", draft: true, skills: ["手眼協調", "核心穩定", "上肢控制"], age: "3–6 歲", desc: "彩色軟式圓盤串在握把軸上的滾輪，可以趴著推著走，也能當推桿推球。（內容待確認）", image: "img/p26.jpg" },
{ id: "p27", name: "按摩彈力繩", cat: "推拉施力", draft: true, skills: ["本體覺", "上肢肌力", "團體合作"], age: "3–6 歲", desc: "一顆顆彩色圓珠串成的彈力繩，可以拉、可以繞、可以多人一起牽著玩。（內容待確認；封面為舊商品圖，珠子顏色可能與實品不同）", image: "img/p27.jpg" },
];

// 後台與雲端內容載入器透過同一份可變資料工作；保留 const，避免其他程式誤把整個陣列換掉。
window.SMARTFUN_CATS = CATS;
window.SMARTFUN_PRODUCTS = PRODUCTS;

// 圖片加速：網頁一律先載壓縮小圖（assets/v/…-s.webp，寬 400），載完再依實際顯示大小換成 -m（800）或 -l（1600）。
// 手機只會換到 m；找不到壓縮版時自動改載原圖。壓縮版用 node _tools/make-variants.mjs 產生。
const V_ORIG = new Map();
const V_KEY = u => new URL(u, location.href).href.replace(/-[sml]\.webp$/, "");
const V = url => { if (!url || typeof url !== "string") return url; const m = url.match(/^(.*assets\/)(.+)\.(png|jpe?g)$/i); if (!m) return url;
  const v = `${m[1]}v/${m[2]}-s.webp`; V_ORIG.set(V_KEY(v), url); return v; };
const REMOTE_IMAGE = /^(?:https?:|data:|blob:)/i;
const IMG = (p, base) => { const src = p.image?.m || p.image?.s || p.image;
  return V(src ? (REMOTE_IMAGE.test(src) ? src : `${base}assets/${src}`) : `${base}assets/img/${p.id}.png`); };
const PHOTO = (src, base) => { const value = src?.m || src?.s || src;
  return V(REMOTE_IMAGE.test(value) ? value : `${base}assets/photos/${value}`); };
(() => {
  const want = img => { const w = (img.clientWidth || img.parentElement?.clientWidth || innerWidth / 2) * (devicePixelRatio || 1);
    return w <= 420 ? "s" : w <= 900 ? "m" : "l"; };
  const up = img => { const s = img.currentSrc || img.src; if (img.dataset.vUp || !/\/assets\/v\/.+-s\.webp$/.test(s)) return;
    img.dataset.vUp = 1; const k = want(img); if (k === "s") return;
    const big = s.replace(/-s\.webp$/, `-${k}.webp`), pre = new Image();
    pre.onload = () => { img.src = big; }; pre.src = big; };
  const hook = img => { if (img.complete && img.naturalWidth) up(img); else img.addEventListener("load", () => up(img), { once: true }); };
  // 壓縮版不存在 → 改載原圖
  document.addEventListener("error", e => { const t = e.target; if (t.tagName !== "IMG" || t.dataset.vFb || !t.src.includes("/assets/v/")) return;
    const o = t.dataset.orig || V_ORIG.get(V_KEY(t.src)); if (o) { t.dataset.vFb = 1; t.src = o; } }, true);
  const scan = root => { if (root.tagName === "IMG") hook(root); root.querySelectorAll?.("img").forEach(hook); };
  new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => n.nodeType === 1 && scan(n)))).observe(document.documentElement, { childList: true, subtree: true });
  addEventListener("DOMContentLoaded", () => scan(document));
  window.vHook = img => { delete img.dataset.vUp; hook(img); };
})();

// 渲染：grid 容器、篩選列容器、卡片模板函式
function initCatalog({ grid, filters, card, base = "../", allLabel = "全部", countEl }) {
  const g = document.querySelector(grid), f = filters && document.querySelector(filters);
  let cur = "全部";
  const draw = () => {
    const list = PRODUCTS.filter(p => cur === "全部" || p.cat === cur);
    list.forEach(p => { const n = (typeof PLAYS !== "undefined" && PLAYS[p.id] || []).length;
      p.badges = n ? `<span class="bdg bdg-n">${n} 種玩法</span>` : ""; });
    g.innerHTML = list.map(p => card(p, IMG(p, base))).join("");
    // 點卡片 → 進教具頁（第二層），帶著目前分類，返回時可以回到同樣的篩選
    g.querySelectorAll("[data-id]").forEach(el => el.addEventListener("click", e => {
      if (e.target.closest("a")) return;
      location.href = `item.html?id=${el.dataset.id}&cat=${encodeURIComponent(cur)}`;
    }));
    if (countEl) document.querySelector(countEl).textContent = `共 ${list.length} 項`;
  };
  if (f) {
    f.innerHTML = ["全部", ...CATS].map(c => `<button data-c="${c}">${c === "全部" ? allLabel : c}</button>`).join("");
    f.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      cur = b.dataset.c; f.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); draw();
    });
    f.querySelector("button").classList.add("on");
  }
  draw();
  // 從教具頁返回時，網址帶 ?cat= 就套用那個分類
  const qc = new URLSearchParams(location.search).get("cat");
  if (qc && f) { const b = f.querySelector(`[data-c="${qc}"]`); if (b) b.click(); }
  window.setCat = c => { const b = f && f.querySelector(`[data-c="${c}"]`); if (b) b.click(); };
}

function openModal(id, base) {
  const p = PRODUCTS.find(x => x.id === id);
  let m = document.getElementById("pm");
  if (!m) { m = document.createElement("div"); m.id = "pm"; document.body.appendChild(m);
    m.addEventListener("click", e => { if (e.target === m || e.target.closest(".pm-x")) m.classList.remove("show"); }); }
  m.innerHTML = `<div class="pm-box"><button class="pm-x" aria-label="關閉">×</button>
    <div class="pm-img"><img src="${IMG(p, base)}" alt="${p.name}"></div>
    <div class="pm-body"><span class="pm-cat">${p.cat}</span><h3>${p.name}</h3><p>${p.desc}</p>
    <dl><dt>訓練能力</dt><dd>${p.skills.join("、")}</dd><dt>適合年齡</dt><dd>${p.age}</dd>
    <dt>玩法</dt><dd>（玩法示範與教案待補）</dd><dt>安全提醒</dt><dd>（待補）</dd></dl>
    <a class="pm-cta" href="#contact" onclick="document.getElementById('pm').classList.remove('show')">詢問這項教具</a></div></div>`;
  m.classList.add("show");
}
