// 看海旅行 住宿投票資料（2026-12-26 Booking.com 官方實景照＋看圖篩選＋互動地圖座標版）
const MY_MAPS_URL = "https://www.google.com/maps/d/viewer?mid=1zJh4G80xrxYhcbgujJ3D3Yl0ex8oERw";
const STAY_MAPS = {
  "1/31（日）宜蘭": {
    "img": "img/map-yilan.png",
    "label": "宜蘭 6 間候選住宿相對位置圖（對照宜蘭市中心與賣捌所）"
  },
  "2/1（一）九份": {
    "img": "img/map-jiufen.png",
    "label": "九份 6 間候選住宿相對位置圖（對照九份老街入口）"
  },
  "2/3（三）台北": {
    "img": "img/map-taipei.png",
    "label": "台北 6 間候選住宿相對位置圖（對照寧夏夜市與迪化街）"
  }
};
const STAY_LANDMARKS = {
  "1/31（日）宜蘭": [
    {
      "name": "⭐ 賣捌所／宜蘭站",
      "lat": 24.755808,
      "lng": 121.756761
    }
  ],
  "2/1（一）九份": [
    {
      "name": "⭐ 九份老街",
      "lat": 25.10721,
      "lng": 121.84241
    }
  ],
  "2/3（三）台北": [
    {
      "name": "⭐ 寧夏夜市",
      "lat": 25.056647,
      "lng": 121.515357
    },
    {
      "name": "⭐ 迪化街",
      "lat": 25.055618,
      "lng": 121.510143
    }
  ]
};
const STAYS = [
  {
    "id": "y1",
    "region": "1/31（日）宜蘭",
    "name": "尹媽媽溫馨小屋",
    "score": "Booking 8.6（58 則）",
    "price": "NT$1,700／間（兩間約 NT$3,400–4,700）",
    "room": "高級雙人房（1 雙人床）｜含早餐｜同價剩 2 間",
    "cancel": "可免費取消",
    "loc": "宜蘭市南橋一路268巷3號｜距宜蘭市中心 3.1 公里（開車至賣捌所約 8 分鐘，附免費停車）",
    "why": "含早餐＋免費取消＋免費停車，CP 值高、環境清幽，原本首選候選之一。",
    "q": "尹媽媽溫馨小屋 宜蘭",
    "booking": "https://www.booking.com/hotel/tw/yin-mama-warm-house.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/107942574.jpg?k=32b09ebcde8916d53f683f3cda8a6e08f2de64b49fc378f131c91559400cd8fc&o=",
        "t": "四柱紗帳雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/107942180.jpg?k=c65fe321e2714d3e7486611baf3f3f02734d72c6ae302bedbfcda4f545bf2b76&o=",
        "t": "建築外觀與民宿招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/107942985.jpg?k=463362e2bc02d5b771c622bdb349a5c44bdfd04c68ff95d073568502a49cea04&o=",
        "t": "衛浴空間與景觀浴缸",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/107942718.jpg?k=bfdd91b4c3f306d40f79e5a20fdcd56815c3bcd9ee68d38bc23c7166dc3e2b50&o=",
        "t": "房內休憩區與壁貼佈置",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/107942703.jpg?k=39d119f0f58daec5c62ce77b04be938738ee37fd2b1870ab267d20ca74094ddf&o=",
        "t": "房內沙發與電視起居區",
        "c": "Booking.com"
      }
    ],
    "short": "尹媽媽",
    "lat": 24.728553,
    "lng": 121.737038
  },
  {
    "id": "y2",
    "region": "1/31（日）宜蘭",
    "name": "【已滿房】26旅店（26 Inn）",
    "score": "Booking 8.4（625 則）",
    "price": "原參考價 NT$1,750／間（目前滿房）",
    "room": "⚠️ 12/26 實查 2027/1/31 已滿房（建議改選其他間）",
    "cancel": "可免費取消｜無需訂金（入住付款）",
    "loc": "宜蘭市和睦路26號｜距宜蘭市中心 0.6 公里（近宜蘭火車站、賣捌所、東門夜市）",
    "why": "就在市中心、走路可到賣捌所與火車站，含早餐又免訂金，2 間同價剛好有房。",
    "q": "26旅店 宜蘭市和睦路26號",
    "booking": "https://www.booking.com/hotel/tw/26lu-dian.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/183484573.jpg?k=49db3de2fac1fbd71c0db7af1a88aa8613264df6122f2b388bd71026466b1e17&o=",
        "t": "明亮雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/580635302.jpg?k=d845e94e17d8d30b058a8cb1d9c4284bede9373383888bbe2646b5e5203d5ca4&o=",
        "t": "旅店建築外觀與入口招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/239476471.jpg?k=aa4509a2b2d4b7ddbb63e2fb39d6bd67a1994cc9091938ca6f264b403b273b19&o=",
        "t": "雙人房與壁掛電視空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/236510904.jpg?k=ec2ba51345c2279b968d37a94613f773e6b1b90d1e6179eefaac512a20391ef0&o=",
        "t": "乾濕分離衛浴與淋浴間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/183010896.jpg?k=c707e9ed85edd83c7d0a396e95b2a03cfdf6192d89868453d22dabd3096d99b2&o=",
        "t": "單人房實景",
        "c": "Booking.com"
      }
    ],
    "short": "26旅店(滿)",
    "lat": 24.75626,
    "lng": 121.757215
  },
  {
    "id": "y3",
    "region": "1/31（日）宜蘭",
    "name": "雲海軒 Sky Ocean",
    "score": "Booking 8.0（66 則）",
    "price": "NT$1,890／間（原價 2,100）",
    "room": "高級雙人房（1 雙人床）｜含早餐｜同價剩 1 間（第 2 間需查他房型）",
    "cancel": "可免費取消",
    "loc": "宜蘭市南橋一路268巷1號｜就在尹媽媽隔壁，距市中心 3.1 公里（田園山景）",
    "why": "退休夫妻經營的田園景觀民宿，含早餐、可借免費腳踏車，安靜舒服。",
    "q": "雲海軒 宜蘭市南橋一路268巷1號",
    "booking": "https://www.booking.com/hotel/tw/yun-hai-xuan.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/87777585.jpg?k=7e31b0e9a7950596e75930c4b60fd0450579ed986cb638947d2e9ffe7166fca8&o=",
        "t": "建築外觀與前院空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/340201698.jpg?k=866a0e7a0fc7c26dd3b8f2ed373d2513ad3155e5f8afd2721dc9591c6d8c37dc&o=",
        "t": "四人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/340201713.jpg?k=8c822f78ee71e66e8e713cbf5ce0529249ee26c6feedb6350a05155c3e30c7ec&o=",
        "t": "樓中樓雙人床區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/340201685.jpg?k=833b82071f5117786b24a2ce5e1c1340a1b0047b34bf4e071d2a471579902893&o=",
        "t": "公共客廳與餐廳空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/340201658.jpg?k=e8e4b0b046d45b7daf5700732ea572f0ecb20ab1007583fd67e21ff4183f77ce&o=",
        "t": "乾濕分離淋浴衛浴",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/340201644.jpg?k=cc3792a1d4691489b8172c45fee9cfecd82c8af48eb3e57ac18676c3ef294d19&o=",
        "t": "玄關與客廳電視牆",
        "c": "Booking.com"
      }
    ],
    "short": "雲海軒",
    "lat": 24.728531,
    "lng": 121.737036
  },
  {
    "id": "y4",
    "region": "1/31（日）宜蘭",
    "name": "夜市橙堡渡假旅館",
    "score": "Booking 8.6（1,045 則）",
    "price": "NT$1,608／間（兩間約 NT$3,216）",
    "room": "雙人房（1 雙人床）｜不含早｜同價剩 5 間（房源充足）",
    "cancel": "可免費取消｜無需訂金（入住付款）",
    "loc": "宜蘭市新民路19號｜距市中心 0.7 公里（步行 3 分鐘到宜蘭火車站、近蘭波與紅樓）",
    "why": "千則高評價 8.6 分、價位最低又免訂金，一次訂兩間最沒壓力。",
    "q": "夜市橙堡渡假旅館 宜蘭市新民路19號",
    "booking": "https://www.booking.com/hotel/tw/ye-shi-cheng-bao-du-jia-lu-guan.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/316058041.jpg?k=825a48c6b635c135d0833f7d0128d26ca5034554d0d2abb96b33e269946fea60&o=",
        "t": "旅館建築外觀與招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/177685174.jpg?k=cc8591519d27714b6197fb44863a5ce21c0c00896bf5978f6b1ef7e72346a286&o=",
        "t": "碎花風格雙床房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/177683848.jpg?k=fc46a6fa7a2761e63b20c707b325a04552edc110c19c028e284c2f190817f87b&o=",
        "t": "清新綠色雙床房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/316054833.jpg?k=ae40c94178affe40398614b85ab6f0ce94e234d51899599c9ffaafc1b6d19020&o=",
        "t": "乾濕分離衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/68429532.jpg?k=4b6fecb85772d97195c898b7cc0b81aa7f5a88d0e12f229bd47e8b56d94b88bc&o=",
        "t": "接待大廳與櫃檯",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/177683894.jpg?k=f666ee1210a613b36f2b5c6c8409495453ffda8c5d18c91eb68ab9fdff1d31a8&o=",
        "t": "粉色客房梳妝區與吊椅",
        "c": "Booking.com"
      }
    ],
    "short": "夜市橙堡",
    "lat": 24.756252,
    "lng": 121.757695
  },
  {
    "id": "y5",
    "region": "1/31（日）宜蘭",
    "name": "Hsueh House（薛宅）",
    "score": "高評價質感老宅",
    "price": "NT$2,180／間（兩間約 NT$4,360）",
    "room": "雙人房｜房況與早餐依 Booking 頁面即時為準",
    "cancel": "依 Booking 頁面公告（建議訂前確認免費取消期限）",
    "loc": "宜蘭市民權路三段60巷50號｜宜蘭市區內（近蘭城晶英紅樓與蘭波）",
    "why": "老宅融合現代設計，衛浴寬敞、一樓有誠實商店與交誼空間，吃晚餐回民宿很近。",
    "q": "Hsueh House 宜蘭市民權路三段60巷50號",
    "booking": "https://www.booking.com/hotel/tw/hsueh-house-yi-lan-xian.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/425721608.jpg?k=bfed1322191ff79f9f4790a6ae3f595c081a719cc1deac52061459976bc59b9c&o=",
        "t": "建築外觀與招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/889835171.jpg?k=1f5a7fed207c710fbdaeea95f8b715c60672cdf96413bd1d38daa66bcd8046a5&o=",
        "t": "客房床頭一隅",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/645599646.jpg?k=4c5dfe6f2d41b7c3f0650e4217649d98779ac5cfc1f2962935fcbd091911609b&o=",
        "t": "房門與入住須知",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/625282161.jpg?k=b1e221655532121b53089e4ee3618f3b415b3f68bd8f4b215574ccafc1aa975c&o=",
        "t": "入口大門與聯絡資訊",
        "c": "Booking.com"
      }
    ],
    "short": "薛宅",
    "lat": 24.760064,
    "lng": 121.739894
  },
  {
    "id": "y6",
    "region": "1/31（日）宜蘭",
    "name": "不想上班 Out and Off",
    "score": "療癒系員山田園民宿",
    "price": "NT$3,400／間（兩間約 NT$6,800）",
    "room": "陽台景觀雙人房（全館僅 4 間）｜房況依 Booking 即時為準",
    "cancel": "依 Booking 頁面公告（建議訂前確認）",
    "loc": "宜蘭縣員山鄉深洲路103號｜離宜蘭市區開車約 10–12 分鐘，四周稻田山景",
    "why": "全館僅 4 間的白色療癒小宅，附陽台賞田園山景，備免費點心與飲料，最有渡假感（預算較高）。",
    "q": "不想上班民宿 員山鄉深洲路103號",
    "booking": "https://www.booking.com/hotel/tw/bu-xiang-shang-ban-out-and-off.zh-tw.html?checkin=2027-01-31&checkout=2027-02-01",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/638239216.jpg?k=3b6e54419555a5fe355f3d84ed2e9d651af9c4d13e004efd523b0c94946fe123&o=",
        "t": "榻榻米落地窗與田園山景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/820290223.jpg?k=2eb8700e991942cc62839650871c9d84c375cfe6b52e33cfae35531802d9d351&o=",
        "t": "日式榻榻米雙床房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/638242759.jpg?k=1d7988681cbece2886ebb63710ed37ea6b0c41a425174fb39f9749e6026c1f0e&o=",
        "t": "雙人房與陽台空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/638242200.jpg?k=8fed36404876d8baa52062f3c7b89ead574dcc4b2b143abe622e5555dc5648fc&o=",
        "t": "衛浴空間與免治馬桶",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/725875408.jpg?k=35a3f61fc52a138ab3f441cf83bfc6808ef3ea5e3a5104b53e9b5eea1f5ae415&o=",
        "t": "頂樓露台與山景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/643608952.jpg?k=2b8f6f93c3df8f4c3dcc1b9c03b1d7e97b3d77770bb00c9a7486f28e95f88382&o=",
        "t": "公共交誼與用餐空間",
        "c": "Booking.com"
      }
    ],
    "short": "不想上班",
    "lat": 24.717724,
    "lng": 121.718442
  },
  {
    "id": "j1",
    "region": "2/1（一）九份",
    "name": "九份高媽媽民宿",
    "score": "Booking 9.2（266 則｜地點 9.8）",
    "price": "NT$1,282／間（原價 1,424）",
    "room": "經濟雙人房（1 雙人床）｜同價剩 1 間（第 2 間需選他房型）",
    "cancel": "可免費取消",
    "loc": "瑞芳區汽車路7之5號｜距九份老街入口僅約 200 公尺（步行不到 1 分鐘）",
    "why": "9.2 超高分、地點 9.8 分，就在老街口超省力，部分房型看得到海景。",
    "q": "九份高媽媽民宿 瑞芳區汽車路7之5號",
    "booking": "https://www.booking.com/hotel/tw/jiu-fen-gao-ma-ma-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/256499989.jpg?k=59126c5dca804d15ca23e891c7d30a894e9da71e01114ff4d87b2ebd314cdd10&o=",
        "t": "海景雙人房實景與窗外山海景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/256499950.jpg?k=a005e2c63e7135e8a8b43c252f6c5077c9c3feed5f91c49ab64eb1a23f80887a&o=",
        "t": "雙床房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/256500017.jpg?k=ab797d187fa2723d5dc37660547c3ce8f31bb0267035fcba517f12d25af42221&o=",
        "t": "衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/827500808.jpg?k=d91787aa221db33b48869f95b9e55ddeb1605b94535277cb928973186482b14a&o=",
        "t": "接待大廳與櫃檯",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/186115314.jpg?k=636f3d41dfa746507f99426578df530fa695348cfd5ae4c2d59f3b87c123cee5&o=",
        "t": "周邊山景與停車空間",
        "c": "Booking.com"
      }
    ],
    "short": "高媽媽",
    "lat": 25.10995,
    "lng": 121.845806
  },
  {
    "id": "j2",
    "region": "2/1（一）九份",
    "name": "九份黃金屋",
    "score": "Booking 8.1（216 則）",
    "price": "NT$1,318／間（原價 1,464）",
    "room": "高級雙人房（1 雙人床）｜含早餐｜同價剩 1 間",
    "cancel": "可免費取消",
    "loc": "瑞芳區輕便路292號｜距九份中心 300 公尺，沿平緩輕便路步行即可進老街",
    "why": "NT$1,318 就含早餐又免費取消，價格非常甜。",
    "q": "九份黃金屋 瑞芳區輕便路292號",
    "booking": "https://www.booking.com/hotel/tw/jiu-fen-huang-jin-wu.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/744546711.jpg?k=a87e7a59739889ea87a79cb3ad95cfd915bde0f94185949be5d19b5910166fd3&o=",
        "t": "海景陽台雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/790783683.jpg?k=4d7263a3b93dc343c512f2912632194dfdce4109ce0ab1d44f8a1f9ebce59a83&o=",
        "t": "海景家庭房與沙發客廳區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/815392073.jpg?k=a40982b00a3f541cc884afe1845bc0219cc3dd41aa9e565f3e7be75399abafdb&o=",
        "t": "私人景觀露台海景與夜景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/819369076.jpg?k=1a430fd1486da9e0f2ac6d40c9e65028077d47bf9212d08cfcafa2bcc7e515a7&o=",
        "t": "木地板雙人房與沙發休憩區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/745643750.jpg?k=a58e9ee34be9eab88659491ef2f93d8b6b09eb05281688c707e978da3374185c&o=",
        "t": "四人房雙床與客廳空間",
        "c": "Booking.com"
      }
    ],
    "short": "黃金屋",
    "lat": 25.109382,
    "lng": 121.843679
  },
  {
    "id": "j3",
    "region": "2/1（一）九份",
    "name": "未央居景觀民宿",
    "score": "Booking 8.4（334 則）",
    "price": "NT$1,377／間（兩間約 NT$2,754）",
    "room": "標準雙人房（無窗）｜同價剩 2 間（可訂有窗／海景房加價）",
    "cancel": "可免費取消｜無需訂金（入住付款）",
    "loc": "瑞芳區輕便路1之1號｜距九份老街入口 200 公尺（輕便路起點、有觀景露台）",
    "why": "免訂金入住付款、剩 2 間剛好可一起訂，步行至老街口約 3–5 分鐘。",
    "q": "未央居景觀民宿 瑞芳區輕便路1之1號",
    "booking": "https://www.booking.com/hotel/tw/wei-yang-ju-jing-guan-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/407058226.jpg?k=b8647d501258e3d79591da779216ba10ec5661002bc3becd82023afc69a038c0&o=",
        "t": "粉色系雙人房全景（含床鋪與窗邊和室區）",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/407058231.jpg?k=2fad934c9a78769136f5a8fbc74176105ff3b73b12b1e43c532fc9e49788aefd&o=",
        "t": "黃色系雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/407058223.jpg?k=1525741fee7fdbc16f66da74214d4b9307c5e308e567ef057b2e721a29860143&o=",
        "t": "淺藍系雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/407058221.jpg?k=8a3ca74530e0fd66d9248a2c7aad00b6fcf058af08117e5b0d5f2b8ea7f2c1de&o=",
        "t": "衛浴空間（含淋浴區與馬桶）",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/407058254.jpg?k=08851cf71e30d9882cf5af45bad23c6a18872fb36d72d61948f2ce0f1aeb215c&o=",
        "t": "戶外階梯與周邊環境",
        "c": "Booking.com"
      }
    ],
    "short": "未央居",
    "lat": 25.111674,
    "lng": 121.84704
  },
  {
    "id": "j4",
    "region": "2/1（一）九份",
    "name": "允誠民宿",
    "score": "Booking 8.8（417 則）",
    "price": "NT$1,512／間（原價 1,680）",
    "room": "小型雙人房（1 雙人床）｜含早餐｜同價剩 1 間",
    "cancel": "可免費取消",
    "loc": "瑞芳區烏勢巷60之1號｜距九份中心 300 公尺，巷內相對安靜",
    "why": "8.8 分高評價＋含早餐＋免費取消，避開主街喧鬧。",
    "q": "允誠民宿 瑞芳區烏勢巷60之1號",
    "booking": "https://www.booking.com/hotel/tw/yun-cheng-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/810115255.jpg?k=c35607d18b2a937e6c0ce8b2643c439833a8caa95233a9854df06287e7d82c12&o=",
        "t": "民宿周邊山海景觀（含合法民宿登記標示）",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/854739943.jpg?k=26df25e4c4eedb2b960b8013bd89f8b684b58de6c8c446fda3990776db345b0f&o=",
        "t": "雙人房實景（含電視、冰箱與書桌）",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/558226598.jpg?k=9858baaf29a817e93eb01255203907985b2387709e64b3ec736a778b79c0538d&o=",
        "t": "雙大床四人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/558246303.jpg?k=4aad31846747bc64b7a9a70e2bfd9148208abf91fdf29d80a1c74aa758a9b420&o=",
        "t": "公共客廳與交誼空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/558243086.jpg?k=b9e6bce2c98fb55ee7813e322521a58904d8e00ae9c0d9986f5fbb3f8b347572&o=",
        "t": "乾濕分離衛浴空間",
        "c": "Booking.com"
      }
    ],
    "short": "允誠",
    "lat": 25.108876,
    "lng": 121.846168
  },
  {
    "id": "j5",
    "region": "2/1（一）九份",
    "name": "九份多桑的店民宿",
    "score": "Booking 9.0（1,194 則）",
    "price": "NT$1,520／間",
    "room": "豪華雙人房（1 雙人床）｜同價剩 1 間",
    "cancel": "可免費取消",
    "loc": "瑞芳區烏勢巷100號｜距九份中心 400 公尺，前有 30 坪觀景庭院",
    "why": "破千則評語維持 9.0 分！台電舊宿舍改建的日式木石懷舊平房，庭院可看山海夜景。",
    "q": "九份多桑的店民宿 瑞芳區烏勢巷100號",
    "booking": "https://www.booking.com/hotel/tw/jiu-fen-duo-sang-de-dian-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/270197191.jpg?k=d6dcb4616437a2b15e12fbc6d532f93d8b4dbf815ffb799bc290e253842f0497&o=",
        "t": "海景雙人房實景（附沙發與觀景窗）",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/802761854.jpg?k=39ce2fd62c83c3f49e83c1c96017633683de914031265ace1ca0d4232cd96c94&o=",
        "t": "民宿入口與庭園外觀",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/271139811.jpg?k=3159110a75369de2567420d03d79e32a2c431e48bf9ffabb44fac81817104cf2&o=",
        "t": "簡約雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/271138314.jpg?k=015a387b88eb45a1936b85c5c26545530c0290b47560aeadc2bcb0b996299383&o=",
        "t": "木質風格衛浴與吧台空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/281276523.jpg?k=d9c946068bda5cac3fe64d921be9745f5abcdb0a9adb59b59d40d40bb52a4e05&o=",
        "t": "戶外遮雨露台與觀海休憩區",
        "c": "Booking.com"
      }
    ],
    "short": "多桑的店",
    "lat": 25.108035,
    "lng": 121.846032
  },
  {
    "id": "j6",
    "region": "2/1（一）九份",
    "name": "九份老街口海景民宿",
    "score": "原本建議（步行 30 秒到老街）",
    "price": "兩間四人房參考價 NT$4,392（約 NT$2,196／間）",
    "room": "四人房兩間｜含早餐｜與全家超商同棟（有輕便路與汽車路雙出入口）",
    "cancel": "依 Booking 頁面公告（建議訂前確認）",
    "loc": "瑞芳區輕便路43號｜下樓 30 秒即九份老街口與全家超商",
    "why": "帶 7 歲小孩搬行李最省力！兩間都是四人房空間大又含早餐。",
    "q": "九份老街口海景民宿 瑞芳區輕便路43號",
    "booking": "https://www.booking.com/hotel/tw/jiu-fen-lao-jie-kou-hai-jing-min-su.zh-tw.html?checkin=2027-02-01&checkout=2027-02-02",
    "photos": [
      {
        "u": "https://pimg.1px.tw/hero789456/1721313894-1914022028-g.jpg",
        "t": "房間內部全景與窗邊臥榻",
        "c": "住客實拍"
      },
      {
        "u": "https://pimg.1px.tw/hero789456/1721313897-1845105951-g.jpg",
        "t": "靠窗海景臥榻與山海視野",
        "c": "住客實拍"
      },
      {
        "u": "https://pimg.1px.tw/hero789456/1721313903-893174241-g.jpg",
        "t": "建築外觀（樓下即全家與老街口）",
        "c": "住客實拍"
      }
    ],
    "short": "老街口海景",
    "lat": 25.110274,
    "lng": 121.845343
  },
  {
    "id": "t1",
    "region": "2/3（三）台北",
    "name": "西悠巢旅台北館（CU Hotel）",
    "score": "Booking 8.2（1,975 則）",
    "price": "NT$1,801／晚（原價 2,741）",
    "room": "標準雙床房（2 單人床）｜含早餐｜獨立衛浴",
    "cancel": "可免費取消｜無需訂金（入住付款）",
    "loc": "大同區民生西路198號｜離寧夏夜市 100 公尺（走路 1 分鐘）、近雙連捷運站",
    "why": "離寧夏夜市最近！NT$1,801 含早餐、免訂金又可免費取消，2 樓交誼廳還可帶夜市小吃回來吃。",
    "q": "西悠巢旅台北館 民生西路198號",
    "booking": "https://www.booking.com/hotel/tw/c-u-taipei.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/374129769.jpg?k=cab3aab5d284de0610377b9e24f1e4746a909a440cb3715b5a0be37a65515078&o=",
        "t": "旅館建築夜間外觀與招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/395836358.jpg?k=0e8750b265f863cb1cc69b5b7cd452a3fa8f64c17e2c7b4a5a7d575d34f5b7f4&o=",
        "t": "紅橘色系上下舖背包客房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/374129850.jpg?k=e0192f8a1d75d270aaaf345ad0f664ed87bb25c3d575fdc55daef2873a3ee2e9&o=",
        "t": "大廳自助入住報到機區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/374896520.jpg?k=804a761bde4dd834de3315a353a55536af0e803352e72cc1358498569905d532&o=",
        "t": "入口大廳走廊與彩繪牆面",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/374896592.jpg?k=0e8abcabfdc3b5bdafa76432825b87b2507aa74807abf6918a74b3abfc126cc1&o=",
        "t": "旅館日間外觀與彩色格柵立面",
        "c": "Booking.com"
      }
    ],
    "short": "西悠巢旅",
    "lat": 25.056992,
    "lng": 121.516299
  },
  {
    "id": "t2",
    "region": "2/3（三）台北",
    "name": "番茄行旅 Tomato TTT Inn",
    "score": "Booking 9.5（672 則｜地點 9.7）",
    "price": "NT$3,175／晚（原價 3,528）",
    "room": "標準雙人房（1 加大雙人床，無景觀）｜同價剩 1 間｜房內附洗脫烘衣機",
    "cancel": "依 Booking 頁面公告（訂前確認取消條款）",
    "loc": "大同區太原路156-2號5樓｜離寧夏夜市 250 公尺、步行至迪化街約 8 分鐘",
    "why": "9.5 傑出超高分設計小旅店，質感極佳且房內有洗脫烘衣機（旅行第 4 天超實用）。",
    "q": "番茄行旅 大同區太原路156-2號",
    "booking": "https://www.booking.com/hotel/tw/fan-qie-xing-lu-hostel-tomato.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/489901030.jpg?k=610631c198d72951119e2cbb89461cd78e7888e4ef9b6f83da4002d903a2c689&o=",
        "t": "復古風雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/613105406.jpg?k=507cbd59bf22c7791307398de35ee15a732ce95791a442ffffc58c9e8f184756&o=",
        "t": "木質風雙人房與書桌區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/489900517.jpg?k=b92519b6e0dbb20dfb9525081219fc7b4893cf095ab5bd8e80a232acb76f3b15&o=",
        "t": "雙人房全景與洗手台空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/489900936.jpg?k=f2b3c7039e942cd10754364396848dc9e54ee55df1100de9b67413b240ba680c&o=",
        "t": "乾濕分離衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/489901077.jpg?k=b7d3a6af8bbfc0e50aafe09a2eec713f12dcab5977f121691a64580a043000fd&o=",
        "t": "寬敞房型梳妝台與休憩區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/489900320.jpg?k=d9fe4493f2fead56315ff1c006e33111d2e049d1dfa8229da4c437a9ccef511e&o=",
        "t": "窗邊市景與綠意採光",
        "c": "Booking.com"
      }
    ],
    "short": "番茄行旅",
    "lat": 25.054867,
    "lng": 121.51636
  },
  {
    "id": "t3",
    "region": "2/3（三）台北",
    "name": "在家行旅 南西館",
    "score": "Booking 9.1（480 則｜地點 9.4）",
    "price": "NT$2,324／晚（原價 4,531）",
    "room": "標準雙人房（1 雙人床）｜獨立衛浴",
    "cancel": "可免費取消",
    "loc": "大同區寧夏路11號2樓｜就在寧夏路上，離夜市 250 公尺",
    "why": "9.1 好極了高分＋NT$2,324 價格漂亮＋免費取消，逛完寧夏走兩步回房。",
    "q": "在家行旅 南西館 寧夏路11號",
    "booking": "https://www.booking.com/hotel/tw/191lu-dian-zhu-xia-fen-guan.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/668106300.jpg?k=936067c8795305bab3ce0767aa5d504e9931128edaddd2491ca2a61df462badd&o=",
        "t": "雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/665888443.jpg?k=8067d493be819c2664c4e92c89b1ede48d36caaaf9224469fd05cd71fdd916c2&o=",
        "t": "客房與沙發休憩區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/668089435.jpg?k=1b13a215806a04d86b2a8d76f54992ca724f38ff9b6e5e715bdefe933829f315&o=",
        "t": "乾濕分離衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/665886058.jpg?k=fa21ee290ba7f5b82b47f816a3f9c877de0165d76829a0f1616b435088b21500&o=",
        "t": "大廳招牌與沙發區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/668084851.jpg?k=dea8dabb5583c29754ce2a49a6d4b81575fcbd0f366bf4294e84acf534b40dea&o=",
        "t": "房內書桌與電視設備",
        "c": "Booking.com"
      }
    ],
    "short": "在家行旅",
    "lat": 25.054715,
    "lng": 121.515004
  },
  {
    "id": "t4",
    "region": "2/3（三）台北",
    "name": "NOA Stay 那那私旅 寧夏館",
    "score": "Booking 8.1（889 則）",
    "price": "NT$2,103／晚（原價 2,337）",
    "room": "標準雙人房（附 SPA 浴缸、1 加大雙人床）｜同價剩 4 間",
    "cancel": "可免費取消｜無需訂金（入住付款）",
    "loc": "大同區寧夏路2號｜離寧夏夜市 300 公尺，下樓即商圈",
    "why": "NT$2,103 就有 SPA 浴缸＋免訂金免費取消，走一整天回房能泡澡很加分。",
    "q": "那那私旅 寧夏館 寧夏路2號",
    "booking": "https://www.booking.com/hotel/tw/zhu-xia-2hao-lu-dian.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/940764145.jpg?k=2aad9d90fb541fc7ae89a6aa6e903a940f50227e89d8ebfe51d264eb5d8adddf&o=",
        "t": "雙人房實景與採光窗景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/902737578.jpg?k=95fe86258c34fa8dcb33df204389e0cd15f6d414a60175ae690cd153ed080283&o=",
        "t": "旅館彩色幾何立面建築外觀",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/940764147.jpg?k=6b78f67db3b24278b4913ac259b18f6cd120ff97b96985c904d6b7595ecc2f5c&o=",
        "t": "靠窗浴缸與客房連通視角",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/940764143.jpg?k=81c527a955c23f2ecf851dceb8a55889e6d50f3b400bd11827e39c267015f3bc&o=",
        "t": "客房書桌、大螢幕電視與休憩區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/940767676.jpg?k=bb4008a679a9d4ee7f735357074695ce7f883bd1ceac8f046e12fd4fb27cee06&o=",
        "t": "景觀浴缸與深色衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/940765326.jpg?k=9a11c7a571753fa732efecb48ae919280b5b643d6f4517c08a56c2fb40f2d63a&o=",
        "t": "洗手台與免治馬桶衛浴空間",
        "c": "Booking.com"
      }
    ],
    "short": "NOA Stay",
    "lat": 25.05439,
    "lng": 121.514706
  },
  {
    "id": "t5",
    "region": "2/3（三）台北",
    "name": "建山大旅社",
    "score": "Booking 8.6（1,263 則）",
    "price": "NT$1,580／晚",
    "room": "標準雙人房（1 雙人床）｜同價剩 5 間｜獨立衛浴",
    "cancel": "可免費取消",
    "loc": "大同區歸綏街182號2至4樓｜離寧夏夜市 350 公尺、離迪化街超近",
    "why": "NT$1,580 最省預算！破千則評價 8.6 分的復古風格旅社，走去迪化街和寧夏夜市都只要幾分鐘。",
    "q": "建山大旅社 歸綏街182號",
    "booking": "https://www.booking.com/hotel/tw/jian-shan-da-lu-she.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/75389439.jpg?k=d4660fa8217f4d478d4b4271910be4d06d3ef89a0af3eb8a81057238b65475f9&o=",
        "t": "紅磚復古雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/61599240.jpg?k=b626d2b2f3790146db9bf0674fc5af01bc1e7c781aa53a0c7bc85f3132c22d71&o=",
        "t": "旅館夜間門面與招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/75384603.jpg?k=8c5ea020e34f1bc8318036bb01d7b6089d9acd9bd01d55678691aab95aca4851&o=",
        "t": "雙人房與客廳休憩區",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/75387292.jpg?k=a0097b38c980a89fd662251a8b6115b8b9b818eae4ff4e21395b5a04d59b16cc&o=",
        "t": "衛浴空間",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/75390630.jpg?k=499853c35d4d48f6015fc5407c255c71e66b21c8f954b03941f24b78012e7fb8&o=",
        "t": "大廳接待櫃檯",
        "c": "Booking.com"
      }
    ],
    "short": "建山大旅社",
    "lat": 25.058092,
    "lng": 121.512229
  },
  {
    "id": "t6",
    "region": "2/3（三）台北",
    "name": "MEANDER 1948 漫步1948",
    "score": "Booking 9.0（1,069 則）",
    "price": "NT$2,750／晚（12/25 查價）",
    "room": "2 位高級雙人房｜含早餐｜老建築紅磚木構翻新",
    "cancel": "依 Booking 頁面公告（建議訂前確認）",
    "loc": "大同區太原路42號｜近台北車站與寧夏夜市（步行約 8 分鐘）",
    "why": "原建議首選！千則評語 9.0 分的質感老宅青旅（獨立雙人房含早餐），隔天往新竹出發也很順。",
    "q": "MEANDER 1948 太原路42號",
    "booking": "https://www.booking.com/hotel/tw/meander-1948.zh-tw.html?checkin=2027-02-03&checkout=2027-02-04",
    "photos": [
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max1024x768/930284615.jpg?k=aa4719c525f1e2753fb09ab779cb9c15bebd381c1952c7de30431f6fd2ed208c&o=",
        "t": "建築外觀與招牌",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/544619668.jpg?k=164e26b4612068e4e79fdea939abbac0c5f7705f5a1c6049c38d53cc95436337&o=",
        "t": "雙人房實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/626208471.jpg?k=d0b999dfaa0edcb7ede0230c9741a4ab21e3755547a726707e87033c13a4103a&o=",
        "t": "公共交誼廳實景",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max500/544621431.jpg?k=e069ab61af806368fb252edb1f51e3631b402ba3bdb33b071eeba0f522dd8a06&o=",
        "t": "挑高公共空間與閣樓網床",
        "c": "Booking.com"
      },
      {
        "u": "https://cf.bstatic.com/xdata/images/hotel/max300/926001380.jpg?k=3b6c3039ce2d63ac4f301d50691362f61a2ee598e0b49b3d18308825398dfcc4&o=",
        "t": "公共廚房中島空間",
        "c": "Booking.com"
      }
    ],
    "short": "MEANDER",
    "lat": 25.050412,
    "lng": 121.515111
  }
];
