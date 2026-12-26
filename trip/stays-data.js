// 看海旅行 住宿投票資料（2026-12-26 Booking.com 查價整理，每晚 6 間共 18 間）
const MY_MAPS_URL = "https://www.google.com/maps/d/viewer?mid=1zJh4G80xrxYhcbgujJ3D3Yl0ex8oERw";
const STAY_MAPS = {
  "1/31（日）宜蘭": { img: "img/map-yilan.png", label: "宜蘭 6 間候選住宿相對位置圖（對照宜蘭市中心與賣捌所）" },
  "2/1（一）九份": { img: "img/map-jiufen.png", label: "九份 6 間候選住宿相對位置圖（對照九份老街入口）" },
  "2/3（三）台北": { img: "img/map-taipei.png", label: "台北 6 間候選住宿相對位置圖（對照寧夏夜市與迪化街）" }
};
const STAYS = [
  // ===== 1/31（日）宜蘭（需 2 間房：2大1間＋2大1小1間）=====
  {
    id: "y1",
    region: "1/31（日）宜蘭",
    name: "尹媽媽溫馨小屋",
    score: "Booking 8.6（58 則）",
    price: "NT$1,700／間（兩間約 NT$3,400–4,700）",
    room: "高級雙人房（1 雙人床）｜含早餐｜同價剩 2 間",
    cancel: "可免費取消",
    loc: "宜蘭市南橋一路268巷3號｜距宜蘭市中心 3.1 公里（開車至賣捌所約 8 分鐘，附免費停車）",
    why: "含早餐＋免費取消＋免費停車，CP 值高、環境清幽，原本首選候選之一。",
    q: "尹媽媽溫馨小屋 宜蘭",
    booking: "https://www.booking.com/hotel/tw/yin-mama-warm-house.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://stayhotel.com.tw/wp-content/uploads/yin-mama-warm-house.jpg", t: "尹媽媽溫馨小屋實景", c: "StayHotel" }
    ]
  },
  {
    id: "y2",
    region: "1/31（日）宜蘭",
    name: "26旅店（26 Inn）",
    score: "Booking 8.4（625 則）",
    price: "NT$1,750／間（兩間約 NT$3,500）",
    room: "標準雙床房（2 單人床）｜含早餐｜同價剩 2 間",
    cancel: "可免費取消｜無需訂金（入住付款）",
    loc: "宜蘭市和睦路26號｜距宜蘭市中心 0.6 公里（近宜蘭火車站、賣捌所、東門夜市）",
    why: "就在市中心、走路可到賣捌所與火車站，含早餐又免訂金，2 間同價剛好有房。",
    q: "26旅店 宜蘭市和睦路26號",
    booking: "https://www.booking.com/hotel/tw/26lu-dian.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://www.26inn.com.tw/images/Default_1.jpg", t: "26旅店外觀與空間", c: "26旅店官網" },
      { u: "https://pimg.1px.tw/air777sky/1487653499-2312483416.jpg?v=1487653528", t: "旅店實景 1", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/air777sky/1487653498-508488175.jpg?v=1487653528", t: "旅店實景 2", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/air777sky/1487653517-3530374271.jpg?v=1487653528", t: "旅店實景 3", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/air777sky/1487653516-2671587376.jpg?v=1487653528", t: "旅店實景 4", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/air777sky/1487653515-3452147091.jpg?v=1487653528", t: "旅店實景 5", c: "Pixnet 住客心得" }
    ]
  },
  {
    id: "y3",
    region: "1/31（日）宜蘭",
    name: "雲海軒 Sky Ocean",
    score: "Booking 8.0（66 則）",
    price: "NT$1,890／間（原價 2,100）",
    room: "高級雙人房（1 雙人床）｜含早餐｜同價剩 1 間（第 2 間需查他房型）",
    cancel: "可免費取消",
    loc: "宜蘭市南橋一路268巷1號｜就在尹媽媽隔壁，距市中心 3.1 公里（田園山景）",
    why: "退休夫妻經營的田園景觀民宿，含早餐、可借免費腳踏車，安靜舒服。",
    q: "雲海軒 宜蘭市南橋一路268巷1號",
    booking: "https://www.booking.com/hotel/tw/yun-hai-xuan.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://stayhotel.com.tw/wp-content/uploads/sky-ocean.jpg", t: "雲海軒民宿實景", c: "StayHotel" },
      { u: "https://pimg.1px.tw/skyoceaninn/1491490635-712761593.jpg?v=1491490657", t: "外觀與環境", c: "雲海軒官方相簿" },
      { u: "https://pimg.1px.tw/skyoceaninn/1491484595-4274851144.jpg?v=1491484648", t: "房型空間 1", c: "雲海軒官方相簿" },
      { u: "https://pimg.1px.tw/skyoceaninn/1491484595-2566148805.jpg?v=1491484648", t: "房型空間 2", c: "雲海軒官方相簿" },
      { u: "https://pimg.1px.tw/skyoceaninn/1491484596-463510347.jpg?v=1491484648", t: "房型空間 3", c: "雲海軒官方相簿" },
      { u: "https://pimg.1px.tw/skyoceaninn/1491484596-2109404911.jpg?v=1491484648", t: "房型空間 4", c: "雲海軒官方相簿" }
    ]
  },
  {
    id: "y4",
    region: "1/31（日）宜蘭",
    name: "夜市橙堡渡假旅館",
    score: "Booking 8.6（1,045 則）",
    price: "NT$1,608／間（兩間約 NT$3,216）",
    room: "雙人房（1 雙人床）｜不含早｜同價剩 5 間（房源充足）",
    cancel: "可免費取消｜無需訂金（入住付款）",
    loc: "宜蘭市新民路19號｜距市中心 0.7 公里（步行 3 分鐘到宜蘭火車站、近蘭波與紅樓）",
    why: "千則高評價 8.6 分、價位最低又免訂金，一次訂兩間最沒壓力。",
    q: "夜市橙堡渡假旅館 宜蘭市新民路19號",
    booking: "https://www.booking.com/hotel/tw/ye-shi-cheng-bao-du-jia-lu-guan.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://ncastle.elbnb.com/images/index_01.jpg", t: "夜市橙堡渡假旅館", c: "官網" },
      { u: "https://ncastle.elbnb.com/flash/dex1.jpg", t: "客房風格", c: "官網" },
      { u: "https://ncastle.elbnb.com/flash/dex2.jpg", t: "室內空間", c: "官網" }
    ]
  },
  {
    id: "y5",
    region: "1/31（日）宜蘭",
    name: "Hsueh House（薛宅）",
    score: "高評價質感老宅",
    price: "NT$2,180／間（兩間約 NT$4,360）",
    room: "雙人房｜房況與早餐依 Booking 頁面即時為準",
    cancel: "依 Booking 頁面公告（建議訂前確認免費取消期限）",
    loc: "宜蘭市民權路三段60巷50號｜宜蘭市區內（近蘭城晶英紅樓與蘭波）",
    why: "老宅融合現代設計，衛浴寬敞、一樓有誠實商店與交誼空間，吃晚餐回民宿很近。",
    q: "Hsueh House 宜蘭市民權路三段60巷50號",
    booking: "https://www.booking.com/hotel/tw/hsueh-house-yi-lan-xian.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/hsueh-house-yi-lan-xian.jpg", t: "Hsueh House 薛宅", c: "PleasantHotels" }
    ]
  },
  {
    id: "y6",
    region: "1/31（日）宜蘭",
    name: "不想上班 Out and Off",
    score: "療癒系員山田園民宿",
    price: "NT$3,400／間（兩間約 NT$6,800）",
    room: "陽台景觀雙人房（全館僅 4 間）｜房況依 Booking 即時為準",
    cancel: "依 Booking 頁面公告（建議訂前確認）",
    loc: "宜蘭縣員山鄉深洲路103號｜離宜蘭市區開車約 10–12 分鐘，四周稻田山景",
    why: "全館僅 4 間的白色療癒小宅，附陽台賞田園山景，備免費點心與飲料，最有渡假感（預算較高）。",
    q: "不想上班民宿 員山鄉深洲路103號",
    booking: "https://www.booking.com/hotel/tw/bu-xiang-shang-ban-out-and-off.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/bu-xiang-shang-ban-out-and-off.jpg", t: "不想上班民宿", c: "PleasantHotels" },
      { u: "https://q-xx.bstatic.com/xdata/images/hotel/max1024x768/820290223.jpg?k=2eb8700e991942cc62839650871c9d84c375cfe6b52e33cfae35531802d9d351&o=", t: "客房與景觀 1", c: "Booking" },
      { u: "https://pix6.agoda.net/hotelImages/59391428/0/734ca5e609ec92e2c818182e7d8752ab.jpg?ce=0&s=800x600", t: "客房與景觀 2", c: "Agoda" },
      { u: "https://pix6.agoda.net/hotelImages/59391428/0/28d0282fa57aa74ff66a792b1431e060.jpg?ce=0&s=800x600", t: "客房與景觀 3", c: "Agoda" },
      { u: "https://pix6.agoda.net/hotelImages/59391428/0/0b59e9036c23948eacc322b81a754fd2.jpg?ce=0&s=800x600", t: "客房與景觀 4", c: "Agoda" },
      { u: "https://q-xx.bstatic.com/xdata/images/hotel/max1024x768/719092298.jpg?k=34f357f534def85ad65375a348568ed46c5a5f7d20e6639d7aed61d79c360259&o=", t: "客房與景觀 5", c: "Booking" }
    ]
  },

  // ===== 2/1（一）九份（需 2 間房）=====
  {
    id: "j1",
    region: "2/1（一）九份",
    name: "九份高媽媽民宿",
    score: "Booking 9.2（266 則｜地點 9.8）",
    price: "NT$1,282／間（原價 1,424）",
    room: "經濟雙人房（1 雙人床）｜同價剩 1 間（第 2 間需選他房型）",
    cancel: "可免費取消",
    loc: "瑞芳區汽車路7之5號｜距九份老街入口僅約 200 公尺（步行不到 1 分鐘）",
    why: "9.2 超高分、地點 9.8 分，就在老街口超省力，部分房型看得到海景。",
    q: "九份高媽媽民宿 瑞芳區汽車路7之5號",
    booking: "https://www.booking.com/hotel/tw/jiu-fen-gao-ma-ma-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://westhotel.com.tw/wp-content/uploads/jiu-fen-gao-ma-ma-min-su.jpg", t: "九份高媽媽民宿", c: "WestHotel" }
    ]
  },
  {
    id: "j2",
    region: "2/1（一）九份",
    name: "九份黃金屋",
    score: "Booking 8.1（216 則）",
    price: "NT$1,318／間（原價 1,464）",
    room: "高級雙人房（1 雙人床）｜含早餐｜同價剩 1 間",
    cancel: "可免費取消",
    loc: "瑞芳區輕便路292號｜距九份中心 300 公尺，沿平緩輕便路步行即可進老街",
    why: "NT$1,318 就含早餐又免費取消，價格非常甜。",
    q: "九份黃金屋 瑞芳區輕便路292號",
    booking: "https://www.booking.com/hotel/tw/jiu-fen-huang-jin-wu.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/jiu-fen-huang-jin-wu.jpg", t: "九份黃金屋", c: "PleasantHotels" }
    ]
  },
  {
    id: "j3",
    region: "2/1（一）九份",
    name: "未央居景觀民宿",
    score: "Booking 8.4（334 則）",
    price: "NT$1,377／間（兩間約 NT$2,754）",
    room: "標準雙人房（無窗）｜同價剩 2 間（可訂有窗／海景房加價）",
    cancel: "可免費取消｜無需訂金（入住付款）",
    loc: "瑞芳區輕便路1之1號｜距九份老街入口 200 公尺（輕便路起點、有觀景露台）",
    why: "免訂金入住付款、剩 2 間剛好可一起訂，步行至老街口約 3–5 分鐘。",
    q: "未央居景觀民宿 瑞芳區輕便路1之1號",
    booking: "https://www.booking.com/hotel/tw/wei-yang-ju-jing-guan-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/wei-yang-ju-jing-guan-min-su.jpg", t: "未央居景觀民宿", c: "PleasantHotels" }
    ]
  },
  {
    id: "j4",
    region: "2/1（一）九份",
    name: "允誠民宿",
    score: "Booking 8.8（417 則）",
    price: "NT$1,512／間（原價 1,680）",
    room: "小型雙人房（1 雙人床）｜含早餐｜同價剩 1 間",
    cancel: "可免費取消",
    loc: "瑞芳區烏勢巷60之1號｜距九份中心 300 公尺，巷內相對安靜",
    why: "8.8 分高評價＋含早餐＋免費取消，避開主街喧鬧。",
    q: "允誠民宿 瑞芳區烏勢巷60之1號",
    booking: "https://www.booking.com/hotel/tw/yun-cheng-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/yun-cheng-min-su.jpg", t: "允誠民宿", c: "PleasantHotels" }
    ]
  },
  {
    id: "j5",
    region: "2/1（一）九份",
    name: "九份多桑的店民宿",
    score: "Booking 9.0（1,194 則）",
    price: "NT$1,520／間",
    room: "豪華雙人房（1 雙人床）｜同價剩 1 間",
    cancel: "可免費取消",
    loc: "瑞芳區烏勢巷100號｜距九份中心 400 公尺，前有 30 坪觀景庭院",
    why: "破千則評語維持 9.0 分！台電舊宿舍改建的日式木石懷舊平房，庭院可看山海夜景。",
    q: "九份多桑的店民宿 瑞芳區烏勢巷100號",
    booking: "https://www.booking.com/hotel/tw/jiu-fen-duo-sang-de-dian-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://img3.okgo.tw/store/info/9064/b20141118173038_9064_0.jpg", t: "多桑的店懷舊木屋", c: "Okgo" },
      { u: "https://img3.okgo.tw/store/info/9064/b20141118173434_9064_1.jpg", t: "觀景庭院與空間", c: "Okgo" },
      { u: "https://img3.okgo.tw/store/info/9064/b20141118173434_9064_2.jpg", t: "客房實景", c: "Okgo" }
    ]
  },
  {
    id: "j6",
    region: "2/1（一）九份",
    name: "九份老街口海景民宿",
    score: "原本建議（步行 30 秒到老街）",
    price: "兩間四人房參考價 NT$4,392（約 NT$2,196／間）",
    room: "四人房兩間｜含早餐｜與全家超商同棟（有輕便路與汽車路雙出入口）",
    cancel: "依 Booking 頁面公告（建議訂前確認）",
    loc: "瑞芳區輕便路43號｜下樓 30 秒即九份老街口與全家超商",
    why: "帶 7 歲小孩搬行李最省力！兩間都是四人房空間大又含早餐。",
    q: "九份老街口海景民宿 瑞芳區輕便路43號",
    booking: "https://www.booking.com/hotel/tw/jiu-fen-lao-jie-kou-hai-jing-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    photos: [
      { u: "https://pimg.1px.tw/hero789456/1721313901-2723101093-g.jpg", t: "九份老街口海景民宿實景 1", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/hero789456/1721313903-893174241-g.jpg", t: "九份老街口海景民宿實景 2", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/hero789456/1721313898-1482741554-g.jpg", t: "九份老街口海景民宿實景 3", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/hero789456/1721313894-1914022028-g.jpg", t: "九份老街口海景民宿實景 4", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/hero789456/1721313897-1845105951-g.jpg", t: "九份老街口海景民宿實景 5", c: "Pixnet 住客心得" }
    ]
  },

  // ===== 2/3（三）台北（2 位住 1 間，寧夏夜市周邊）=====
  {
    id: "t1",
    region: "2/3（三）台北",
    name: "西悠巢旅台北館（CU Hotel）",
    score: "Booking 8.2（1,975 則）",
    price: "NT$1,801／晚（原價 2,741）",
    room: "標準雙床房（2 單人床）｜含早餐｜獨立衛浴",
    cancel: "可免費取消｜無需訂金（入住付款）",
    loc: "大同區民生西路198號｜離寧夏夜市 100 公尺（走路 1 分鐘）、近雙連捷運站",
    why: "離寧夏夜市最近！NT$1,801 含早餐、免訂金又可免費取消，2 樓交誼廳還可帶夜市小吃回來吃。",
    q: "西悠巢旅台北館 民生西路198號",
    booking: "https://www.booking.com/hotel/tw/c-u-taipei.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/c-u-taipei.jpg", t: "西悠巢旅台北館", c: "PleasantHotels" },
      { u: "https://pimg.1px.tw/ta40219/1672147237-3517875081-g.jpg", t: "館內空間 1", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/ta40219/1672147502-4020832901-g.jpg", t: "館內空間 2", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/ta40219/1672147506-1397318190-g.jpg", t: "館內空間 3", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/ta40219/1672147449-1037078180-g.jpg", t: "館內空間 4", c: "Pixnet 住客心得" },
      { u: "https://pimg.1px.tw/ta40219/1672147497-2672681136-g.jpg", t: "館內空間 5", c: "Pixnet 住客心得" }
    ]
  },
  {
    id: "t2",
    region: "2/3（三）台北",
    name: "番茄行旅 Tomato TTT Inn",
    score: "Booking 9.5（672 則｜地點 9.7）",
    price: "NT$3,175／晚（原價 3,528）",
    room: "標準雙人房（1 加大雙人床，無景觀）｜同價剩 1 間｜房內附洗脫烘衣機",
    cancel: "依 Booking 頁面公告（訂前確認取消條款）",
    loc: "大同區太原路156-2號5樓｜離寧夏夜市 250 公尺、步行至迪化街約 8 分鐘",
    why: "9.5 傑出超高分設計小旅店，質感極佳且房內有洗脫烘衣機（旅行第 4 天超實用）。",
    q: "番茄行旅 大同區太原路156-2號",
    booking: "https://www.booking.com/hotel/tw/fan-qie-xing-lu-hostel-tomato.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://static.wixstatic.com/media/585ca5_83872a579d5440c4966186ee7a266d02~mv2.jpg/v1/crop/x_1126,y_0,w_4755,h_4672/fill/w_229,h_225,al_c,q_80,usm_0.66_1.00_0.01,enc_avif,quality_auto/DSC01169.jpg", t: "番茄行旅客房", c: "官網" },
      { u: "https://static.wixstatic.com/media/a7b4cf_0d900f6071bb46018e79d60f7dbe4028~mv2.jpg/v1/crop/x_968,y_0,w_4080,h_4000/fill/w_229,h_225,al_c,q_80,usm_0.66_1.00_0.01,enc_avif,quality_auto/006_JPG.jpg", t: "設計細節", c: "官網" },
      { u: "https://static.wixstatic.com/media/585ca5_d191f2c0d64540c9967f1a0894f63353~mv2.jpg/v1/crop/x_0,y_1192,w_4608,h_4528/fill/w_229,h_225,al_c,q_80,usm_0.66_1.00_0.01,enc_avif,quality_auto/DSC00390.jpg", t: "旅店空間", c: "官網" }
    ]
  },
  {
    id: "t3",
    region: "2/3（三）台北",
    name: "在家行旅 南西館",
    score: "Booking 9.1（480 則｜地點 9.4）",
    price: "NT$2,324／晚（原價 4,531）",
    room: "標準雙人房（1 雙人床）｜獨立衛浴",
    cancel: "可免費取消",
    loc: "大同區寧夏路11號2樓｜就在寧夏路上，離夜市 250 公尺",
    why: "9.1 好極了高分＋NT$2,324 價格漂亮＋免費取消，逛完寧夏走兩步回房。",
    q: "在家行旅 南西館 寧夏路11號",
    booking: "https://www.booking.com/hotel/tw/191lu-dian-zhu-xia-fen-guan.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://stayhotel.com.tw/wp-content/uploads/191-hotel-ninxia.jpg", t: "在家行旅南西館", c: "StayHotel" }
    ]
  },
  {
    id: "t4",
    region: "2/3（三）台北",
    name: "NOA Stay 那那私旅 寧夏館",
    score: "Booking 8.1（889 則）",
    price: "NT$2,103／晚（原價 2,337）",
    room: "標準雙人房（附 SPA 浴缸、1 加大雙人床）｜同價剩 4 間",
    cancel: "可免費取消｜無需訂金（入住付款）",
    loc: "大同區寧夏路2號｜離寧夏夜市 300 公尺，下樓即商圈",
    why: "NT$2,103 就有 SPA 浴缸＋免訂金免費取消，走一整天回房能泡澡很加分。",
    q: "那那私旅 寧夏館 寧夏路2號",
    booking: "https://www.booking.com/hotel/tw/zhu-xia-2hao-lu-dian.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://pleasanthotels.com.tw/wp-content/uploads/zhu-xia-2hao-lu-dian.jpg", t: "NOA Stay 寧夏館", c: "PleasantHotels" }
    ]
  },
  {
    id: "t5",
    region: "2/3（三）台北",
    name: "建山大旅社",
    score: "Booking 8.6（1,263 則）",
    price: "NT$1,580／晚",
    room: "標準雙人房（1 雙人床）｜同價剩 5 間｜獨立衛浴",
    cancel: "可免費取消",
    loc: "大同區歸綏街182號2至4樓｜離寧夏夜市 350 公尺、離迪化街超近",
    why: "NT$1,580 最省預算！破千則評價 8.6 分的復古風格旅社，走去迪化街和寧夏夜市都只要幾分鐘。",
    q: "建山大旅社 歸綏街182號",
    booking: "https://www.booking.com/hotel/tw/jian-shan-da-lu-she.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://westhotel.com.tw/wp-content/uploads/jian-shan-da-lu-she.jpg", t: "建山大旅社", c: "WestHotel" }
    ]
  },
  {
    id: "t6",
    region: "2/3（三）台北",
    name: "MEANDER 1948 漫步1948",
    score: "Booking 9.0（1,069 則）",
    price: "NT$2,750／晚（12/25 查價）",
    room: "2 位高級雙人房｜含早餐｜老建築紅磚木構翻新",
    cancel: "依 Booking 頁面公告（建議訂前確認）",
    loc: "大同區太原路42號｜近台北車站與寧夏夜市（步行約 8 分鐘）",
    why: "原建議首選！千則評語 9.0 分的質感老宅青旅（獨立雙人房含早餐），隔天往新竹出發也很順。",
    q: "MEANDER 1948 太原路42號",
    booking: "https://www.booking.com/hotel/tw/meander-1948.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    photos: [
      { u: "https://staymeander.com/upload/2025_12_22/5_20251222173218ja52xvzgL1.jpg", t: "MEANDER 1948 紅磚老宅空間", c: "官網" },
      { u: "https://staymeander.com/upload/2025_12_22/5_20251222173219cu1y2kj2i4.png", t: "公共交誼空間", c: "官網" },
      { u: "https://staymeander.com/upload/2026_01_29/13_202601291636374zxspu0.jpg", t: "客房實景", c: "官網" }
    ]
  }
];
