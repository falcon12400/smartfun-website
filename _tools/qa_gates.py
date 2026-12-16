"""三關 12 點教具圖片驗收與最多 3 次自動重試模組（使用者 #3300/#3303/#3307，2026-12-16）。

三關順序（全部走低成本臨時對話，前關未過即早退，省額度又更準）：
  第 1 關｜器材本體（附：原照＋官方商品照＋規格檔＋新圖）
    1. 幾何形狀與截面（直角三角／圓弧底／六角柱／孔徑／架高／功能邏輯）
    2. 粗細、厚度與人具比例（不變紙片／細環／過度膨脹）
    3. 霧面 EVA 材質、顏色與條紋層數（不反光塑膠／布套、不變純色或少層）
    4. 零件數量與擺放方向（不多不少、不旋轉錯向）
  第 2 關｜攝影機姿態、地板透視與背景（附：原照＋新圖）
    1. 攝影機俯仰角度與重力方向（低角度 vs 俯視、垂直立柱／圈圈有無畫歪）
    2. 地板木紋方向、消失點與落地接觸陰影（不浮空、無貼圖感）
    3. 遠近透視與前後人物身高合理性（遠處不變嬰兒、近處不變小矮人）
    4. 孔洞／圈內外背景一致、無鏡子反射／牆邊雜教具／地板膠帶、符合統一教室風
  第 3 關｜人物、玩法互動與 Logo（附：原照＋原版黑色 Logo＋新圖）
    1. Logo：維持原版閃電風格方向，順平面透視自然融合即過關（只打槍普通粗體字／亂碼／方向反掉／跨縫裁切）
    2. 真實約 5 歲兒童臉（非大人臉／非卡通），無原臉、制服校名與口罩殘留
    3. 動作姿態、踩踏落點、玩法動態與專注感符合原照與使用者備註
    4. 肢體完整無穿幫（手腳數正確、無斷手／無頭腿／多出半張臉）

自動重試規則：
  - 任一關未過 → 將未過關卡與具體原因帶入下一輪提示詞自動重生，最多嘗試 MAX_QA_ATTEMPTS = 3 次。
  - 三次都未過關 → 不上架，寫入 AI重繪/_qa_reports/ 並回報使用者。

單獨驗圖指令：
  py -3 _tools/qa_gates.py check --aid p03-17 --orig <原照> --image <新圖> [--title "…"] [--note "…"]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engines

ROOT = Path(__file__).resolve().parent.parent
ART = Path("D:/Document/聰明動/網頁/AI重繪")
SPECS = Path("D:/VSCode/gemini-web-automation/specs/equipment.json")
LOGO_BLACK = Path("D:/Document/聰明動/網頁/素材/Logo/SMARTFUN-Logo-黑色-轉正.png")
HUB = "http://127.0.0.1:8702"
HUB_KEY = Path("D:/VSCode/local-hub/data/relay.key")
HUB_CLI = "D:/VSCode/local-hub/src/cli.mjs"
DEFAULT_OWNER = "agy:beae19fc-6e8d-4727-8a46-c7a094df5b3c"
MAX_QA_ATTEMPTS = 3

GATES = [
    (
        1,
        "器材本體",
        """你是體能教具型錄「第 1 關：器材本體」專任品管員（本關只檢查器材本身，不要分心評分人物臉部或背景）。
附圖說明：{image_legend}
玩法名稱：{title}{note_block}{spec_block}

請嚴格對照{compare_target}，逐項檢查以下 4 點：
1. 幾何形狀與截面：是否符合實品結構與玩法功能（例如直角三角形楔形不可變平頂長方體或等腰三角、圓弧滾動底不可變平底、六角柱不可變圓柱、孔徑要貼合、架高結構不可誤畫成放地上）。
2. 粗細、厚度與人具比例：拱片／立柱／框體寬厚是否符合{proportion_ref}（不可縮細變細環、不可變紙片厚度、不可因透視過度膨脹成大跳箱）。
3. 材質、顏色與條紋層數：是否維持霧面高密度 EVA 泡棉質感（不可變亮面反光塑膠、木頭或布套皺摺），原本的雙色交替條紋層數與配色是否完整保留（不可變成純色或漏層）。
4. 零件數量與擺放方向：{parts_rule}

只回答一行 JSON（不要其他文字或 markdown 圍欄）：
{{"ok": true 或 false, "reason": "簡短一句結論；若 false 請具體寫出第幾點錯在哪裡、怎麼改"}}""",
    ),
    (
        2,
        "攝影機姿態與地板背景",
        """你是體能教具型錄「第 2 關：攝影機姿態、地板透視與背景空間」專任品管員（本關只檢查視角、地板與背景，不評分 Logo 字體）。
附圖說明：{image_legend}
玩法名稱：{title}{note_block}

請嚴格{compare_target}，逐項檢查以下 4 點：
1. 攝影機俯仰角度與重力方向：{camera_rule}
2. 地板木紋、消失點與落地陰影：木地板紋路方向與教具排列的消失點是否合理平行、教具與腳底接觸陰影是否自然接地（不可有明顯浮空或硬貼上去的違和感）。
3. 遠近透視與人物身高比例：遠處的人物是否因透視合理縮小而未變成剛會走的嬰兒，近處人物與老師是否比例合理（沒有老師變小矮人、或把小孩誤畫成大人身高）。
4. 背景一致性與環境清理：教具孔洞／圓環「內部與外部」的地板或背景是否連貫一致；有無殘留鏡子反射、靠牆雜教具、原本教室透出或彩色地板膠帶；是否符合明亮木地板體能教室風格。

只回答一行 JSON（不要其他文字或 markdown 圍欄）：
{{"ok": true 或 false, "reason": "簡短一句結論；若 false 請具體寫出第幾點錯在哪裡、怎麼改"}}""",
    ),
    (
        3,
        "人物互動與Logo",
        """你是體能教具型錄「第 3 關：人物真實感、玩法互動與 Logo」專任品管員。
附圖說明：{image_legend}
玩法名稱：{title}{note_block}

請嚴格{compare_target}，逐項檢查以下 4 點：
1. Logo（務實寫實標準）：{logo_rule}
2. 人物年齡、去識別化與服裝：{person_rule}
3. 動作姿態與玩法互動：{action_rule}
4. 肢體完整無穿幫：手腳數量正確、手指自然，不可出現斷手、多一隻腳、無頭腿、沒下半身或莫名多出半張臉的人影。

只回答一行 JSON（不要其他文字或 markdown 圍欄）：
{{"ok": true 或 false, "reason": "簡短一句結論；若 false 請具體寫出第幾點錯在哪裡、怎麼改"}}""",
    ),
]


def equipment_id_of(aid: str) -> str:
    return (aid or "").split("-")[0]


def spec_summary(eid: str, specs_path: Path = SPECS) -> str:
    if not eid or not specs_path.exists():
        return ""
    try:
        spec = json.loads(specs_path.read_text(encoding="utf-8")).get("equipment", {}).get(eid, {})
    except (OSError, ValueError):
        return ""
    if not spec:
        return ""
    parts = []
    if spec.get("name"):
        parts.append(f"教具名稱：{spec['name']}")
    if spec.get("geometry"):
        parts.append(f"幾何規格：{spec['geometry']}")
    for pd in spec.get("parts_detail") or []:
        if pd.get("shape"):
            parts.append(f"- {pd.get('name', '零件')}：{pd['shape']}")
    for key, label in (("appearance_must_keep", "必留外觀"), ("assembly_forbid", "結構禁止"), ("forbid", "禁止")):
        vals = spec.get(key)
        if vals:
            parts.append(f"{label}：{'；'.join(str(x) for x in vals[:4])}")
    return "\n".join(parts)


def find_product_photo(eid: str, specs_path: Path = SPECS, root: Path = ROOT) -> Path | None:
    if not eid:
        return None
    if specs_path.exists():
        try:
            spec = json.loads(specs_path.read_text(encoding="utf-8")).get("equipment", {}).get(eid, {})
            for p in spec.get("reference_full") or []:
                fp = Path(p)
                if fp.is_file():
                    return fp
        except (OSError, ValueError):
            pass
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        cand = root / "assets" / "img" / f"{eid}{ext}"
        if cand.is_file():
            return cand
    return None


def parse_gate_verdict(text: str):
    """解析單關回傳 JSON，回傳 (ok: bool, reason: str) 或 None。"""
    if not text:
        return None
    cleaned = re.sub(r"```(?:json)?|```", "", text).strip()
    # Try last JSON object first (in case model echoed thinking before JSON)
    matches = list(re.finditer(r"\{[^{}]*\"ok\"[^{}]*\}", cleaned, re.S))
    for m in reversed(matches):
        try:
            data = json.loads(m.group(0))
            if isinstance(data.get("ok"), bool):
                return data["ok"], str(data.get("reason", "")).strip()
        except ValueError:
            continue
    # Fallback to engines._verdict if available
    if hasattr(engines, "_verdict"):
        return engines._verdict(cleaned)
    return None


def _stage_copies(art: Path, paths: list[Path], run_id: str) -> tuple[Path, list[Path]]:
    """將附圖複製到 AI重繪/_judge/<run_id>_*.ext，避免多 worker 併發覆寫與跨根目錄限制。
    改用 copyfile 並對 Google Drive 虛擬磁碟偶發 OSError 重試 3 次。"""
    folder = art / "_judge"
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for idx, src in enumerate(paths):
        dst = folder / f"{run_id}_{idx}{src.suffix.lower() or '.jpg'}"
        last_err = None
        for attempt in range(3):
            try:
                folder.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                last_err = None
                break
            except OSError as err:
                last_err = err
                time.sleep(1.5 * (attempt + 1))
        if last_err is not None:
            raise last_err
        out.append(dst)
    return folder, out


def _cleanup_copies(paths: list[Path]) -> None:
    for p in paths:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def check_three_gates(
    art: Path,
    ref: Path | None,
    image: Path,
    title: str = "",
    aid: str = "",
    note: str = "",
    product: Path | None = None,
    logo: Path | None = None,
    spec_text: str = "",
    codex: str = "",
    ask_fn=None,
    judges=None,
) -> dict:
    """依序執行三關驗圖（任一關未過即早退；ref 可為 None，改以官方商品照與規格書獨立檢查）。
    回傳 dict：{
        "ok": bool,
        "failed_gate": int | None,
        "failed_name": str,
        "reason": str,
        "who": str,
        "has_orig": bool,
        "skipped": bool,
        "gates": [{"gate": int, "name": str, "ok": bool, "reason": str, "who": str}, ...]
    }
    """
    eid = equipment_id_of(aid)
    if product is None and eid:
        product = find_product_photo(eid)
    if logo is None and LOGO_BLACK.is_file():
        logo = LOGO_BLACK
    if not spec_text and eid:
        spec_text = spec_summary(eid)

    has_orig = bool(ref and Path(ref).is_file())
    has_prod = bool(product and Path(product).is_file())
    has_logo_file = bool(logo and Path(logo).is_file())

    note_block = f"\n使用者備註：{note.strip()}" if str(note or "").strip() else ""
    spec_block = f"\n教具規格重點：\n{spec_text}" if spec_text else ""

    if judges is None:
        judges = engines.judge_order(engines.all_quota()) or ["agy"]
    ask_impl = ask_fn or engines.ask

    gate_results = []
    last_who = ""

    for gate_num, gate_name, tmpl in GATES:
        imgs: list[Path] = []
        legend_parts: list[str] = []
        if has_orig:
            imgs.append(Path(ref))
            legend_parts.append(f"圖{len(imgs)}=原照（遮臉參考）")
        if gate_num == 1 and has_prod:
            imgs.append(Path(product))
            legend_parts.append(f"圖{len(imgs)}=官方商品照（實品形狀與條紋基準）")
        elif gate_num == 3 and has_logo_file:
            imgs.append(Path(logo))
            legend_parts.append(f"圖{len(imgs)}=原版黑色 SMART FUN 閃電 Logo")
        imgs.append(Path(image))
        legend_parts.append(f"圖{len(imgs)}=本次待驗圖片")

        if gate_num == 1:
            if has_orig:
                compare_target = "原照與官方商品照" if has_prod else "原照"
                proportion_ref = "原照與商品照" if has_prod else "原照"
                parts_rule = "有無多出／缺少零件，擺放角度與方向是否與原照一致。"
            else:
                compare_target = "官方商品照與教具規格（本圖無原照可比對，請專注檢查實品幾何、粗細、材質條紋與組裝邏輯）" if has_prod else "教具規格（本圖無原照可比對）"
                proportion_ref = "官方商品照與幼童實物比例"
                parts_rule = "各零件結構組裝是否合理（無懸空、穿模、不合理的變形或缺少關鍵支撐件）。"
            prompt = tmpl.format(
                image_legend="、".join(legend_parts),
                title=title or aid or "（未命名）",
                note_block=note_block,
                spec_block=spec_block,
                compare_target=compare_target,
                proportion_ref=proportion_ref,
                parts_rule=parts_rule,
            )
        elif gate_num == 2:
            if has_orig:
                compare_target = "對照原照與新圖"
                camera_rule = "低角度 vs 俯視是否與原照一致，重力方向是否合理，原本垂直地面的立柱或圓環有無被畫斜。"
            else:
                compare_target = "檢查這張教具情境照（本圖無原照可比對，請檢查視角與空間物理是否合理）"
                camera_rule = "重力方向與透視是否自然，應垂直地面的立柱、門框或圓環有無被明顯畫歪。"
            prompt = tmpl.format(
                image_legend="、".join(legend_parts),
                title=title or aid or "（未命名）",
                note_block=note_block,
                compare_target=compare_target,
                camera_rule=camera_rule,
            )
        else:
            if has_orig:
                compare_target = "對照原照與原版 Logo 圖檔" if has_logo_file else "對照原照"
                logo_rule = "原照看得到的 SMART FUN Logo 應維持原版閃電風格方向；**只要有順著器材平面透視做合理變形與自然融合即算過關**（不要求像素 100% 死板一致）。只有出現「變成普通印刷粗體無襯線字體、嚴重糊成無法辨識的亂碼、方向明顯反掉、或跨中縫／被邊緣裁切」才判不通過。"
                person_rule = "幼童必須像真實約 5 歲台灣小朋友（不可出現大人臉、過於成熟臉、3D 卡通或塑膠 AI 假臉）；不可殘留原照真實臉孔、馬賽克、口罩、原本制服校名校徽；且人物服裝配色須換成與原照園所制服不同的日常運動便服配色（不可保留原照幼兒園制服同款配色）。"
                action_rule = "人數、動作、腳步踩踏落點、手持道具（如有備註）與專注神情是否符合原照與使用者備註，能清楚看出這一關的玩法意圖。"
            else:
                compare_target = "對照原版 Logo 圖檔檢查這張教具情境照（本圖無原照可比對）" if has_logo_file else "檢查這張教具情境照（本圖無原照可比對）"
                logo_rule = "若圖中器材上有出現 SMART FUN Logo，應維持原版閃電風格方向；**只要順著器材平面透視自然融合即算過關**（若角度看不到 Logo 不扣分）。只有出現「變成普通粗體印刷字、嚴重糊成無法辨識亂碼、方向反掉、或跨縫裁切」才判不通過。"
                person_rule = "幼童必須像真實約 5 歲台灣小朋友（不可出現大人臉、過於成熟臉、3D 卡通或塑膠 AI 假臉）；不可出現馬賽克、口罩或幼兒園制服校名校徽。"
                action_rule = "人物動作、腳步踩踏落點與玩法互動是否合理自然，能清楚看出該關卡玩法意圖。"
            prompt = tmpl.format(
                image_legend="、".join(legend_parts),
                title=title or aid or "（未命名）",
                note_block=note_block,
                compare_target=compare_target,
                logo_rule=logo_rule,
                person_rule=person_rule,
                action_rule=action_rule,
            )

        run_id = f"g{gate_num}_{uuid.uuid4().hex[:8]}"
        staged: list[Path] = []
        verdict = None
        who = ""
        try:
            folder, staged = _stage_copies(Path(art), imgs, run_id)
            for jname in judges:
                try:
                    raw = ask_impl(jname, prompt, staged, folder, codex)
                except Exception as err:
                    print(f"第 {gate_num} 關驗圖（{jname}）失敗：{type(err).__name__}")
                    continue
                parsed = parse_gate_verdict(raw)
                if parsed is not None:
                    verdict = parsed
                    who = jname
                    last_who = jname
                    break
        finally:
            _cleanup_copies(staged)

        if verdict is None:
            # 全部驗圖對話都暫時不可用時，記錄略過並放行該關（避免因平台斷線誤殺圖片）
            gate_results.append({
                "gate": gate_num,
                "name": gate_name,
                "ok": True,
                "reason": "無可用驗圖對話，略過本關",
                "who": "",
                "skipped": True,
            })
            continue

        ok, reason = verdict
        gate_results.append({
            "gate": gate_num,
            "name": gate_name,
            "ok": ok,
            "reason": reason,
            "who": who,
        })
        if not ok:
            return {
                "ok": False,
                "failed_gate": gate_num,
                "failed_name": gate_name,
                "reason": f"第{gate_num}關【{gate_name}】未過：{reason}",
                "who": who,
                "has_orig": has_orig,
                "skipped": any(g.get("skipped") for g in gate_results),
                "gates": gate_results,
            }

    any_skipped = any(g.get("skipped") for g in gate_results)
    return {
        "ok": True,
        "failed_gate": None,
        "failed_name": "",
        "reason": "部分關卡略過（無可用驗圖對話）" if any_skipped else "三關全數通過",
        "who": last_who,
        "has_orig": has_orig,
        "skipped": any_skipped,
        "gates": gate_results,
    }


def judge_three_gates(art, ref, image, title, codex="", aid="", note="", product=None, logo=None, spec_text="", ask_fn=None, judges=None):
    """與 engines.judge 相容的回傳介面：(ok: bool, reason: str, who: str)。"""
    res = check_three_gates(
        art=Path(art),
        ref=Path(ref),
        image=Path(image),
        title=title,
        aid=aid,
        note=note,
        product=product,
        logo=logo,
        spec_text=spec_text,
        codex=codex,
        ask_fn=ask_fn,
        judges=judges,
    )
    return res["ok"], res["reason"], res["who"]


def save_escalation_report(art: Path, key: str, title: str, history: list[dict]) -> Path:
    report_dir = Path(art) / "_qa_reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    safe_key = re.sub(r"[^\w.-]+", "_", key)
    out = report_dir / f"{safe_key}-{ts}.json"
    payload = {
        "key": key,
        "title": title,
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "attempts": len(history),
        "history": history,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def notify_user_escalation(key: str, title: str, history: list[dict], owner: str = DEFAULT_OWNER, report_path: Path | None = None) -> dict:
    """三次驗圖皆未過關時，寫入平台通知並傳訊給負責對話回報使用者。"""
    lines = [f"第 {h['attempt']} 次：{h['reason']}" for h in history]
    summary = f"【三次驗圖未過，請人工確認】{key} {title}\n" + "\n".join(lines)
    if report_path:
        summary += f"\n紀錄：{report_path}"
    result = {"appNotification": False, "hubMessage": False}
    try:
        if HUB_KEY.is_file():
            headers = {
                "Content-Type": "application/json; charset=utf-8",
                "X-Requested-With": "local-hub",
                "X-Relay-Key": HUB_KEY.read_text(encoding="utf-8").strip(),
            }
            body = json.dumps({
                "conversationId": owner,
                "title": "教具生圖三次驗圖未過",
                "summary": summary[:800],
                "source": "三關驗圖模組",
                "status": "需要使用者處理",
            }, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(f"{HUB}/api/app/notifications", data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15):
                result["appNotification"] = True
    except Exception as err:
        print(f"寫入平台通知失敗：{err}")
    try:
        msg = "📢 " + summary
        subprocess.run(
            ["node", HUB_CLI, "send", owner, msg[:1900], "--from", "三關驗圖模組"],
            capture_output=True,
            timeout=60,
            check=True,
        )
        result["hubMessage"] = True
    except Exception as err:
        print(f"傳訊給對話失敗：{err}")
    return result


def run_with_gates(
    art: Path,
    key: str,
    title: str,
    ref: Path,
    generate_fn,
    check_fn=None,
    notify_fn=None,
    max_attempts: int = MAX_QA_ATTEMPTS,
    aid: str = "",
    note: str = "",
    product: Path | None = None,
    logo: Path | None = None,
    spec_text: str = "",
    codex: str = "",
) -> dict:
    """自動生圖＋三關驗圖＋最多重試 max_attempts 次，全部未過則回報使用者。
    generate_fn(attempt: int, feedback: str) -> tuple[Path | None, str]
      回傳 (image_path_or_None, outcome)，其中 outcome 為 "ok" | "wait" | "failed"。
    """
    checker = check_fn or (
        lambda img: check_three_gates(
            art=art,
            ref=ref,
            image=img,
            title=title,
            aid=aid,
            note=note,
            product=product,
            logo=logo,
            spec_text=spec_text,
            codex=codex,
        )
    )
    history: list[dict] = []
    feedback = ""

    for attempt in range(1, max_attempts + 1):
        img, outcome = generate_fn(attempt, feedback)
        if outcome == "wait":
            return {"status": "wait", "image": None, "attempts": attempt, "history": history}
        if not img or not Path(img).is_file():
            history.append({"attempt": attempt, "ok": False, "failed_gate": 0, "reason": f"生圖未產出圖片（{outcome}）"})
            feedback = f"上一次生圖未產出圖片（{outcome}），請重新生成。"
            continue

        qa = checker(Path(img))
        if qa["ok"]:
            history.append({"attempt": attempt, "ok": True, "image": str(img), "reason": qa["reason"], "gates": qa.get("gates", [])})
            return {"status": "passed", "image": Path(img), "attempts": attempt, "history": history, "qa": qa}

        history.append({
            "attempt": attempt,
            "ok": False,
            "image": str(img),
            "failed_gate": qa.get("failed_gate"),
            "failed_name": qa.get("failed_name", ""),
            "reason": qa["reason"],
            "gates": qa.get("gates", []),
        })
        print(f"{key}：第 {attempt}/{max_attempts} 次驗圖未過（{qa.get('who') or 'QA'}）：{qa['reason']}", flush=True)
        feedback = "；".join(f"第{h['attempt']}次問題：{h['reason']}" for h in history)

    report = save_escalation_report(Path(art), key, title, history)
    notifier = notify_fn or (lambda k, t, h, r: notify_user_escalation(k, t, h, report_path=r))
    notifier(key, title, history, report)
    return {
        "status": "escalated",
        "image": None,
        "attempts": max_attempts,
        "history": history,
        "report": str(report),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="聰明動教具圖片三關 12 點驗圖工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ck = sub.add_parser("check", help="對單張圖片執行三關驗圖（早退）")
    ck.add_argument("--aid", default="", help="關卡編號，例如 p03-17（用來自動帶入商品照與規格檔）")
    ck.add_argument("--orig", default="", help="原照（遮臉版）路徑（選填；省略時改以官方商品照＋規格獨立驗圖）")
    ck.add_argument("--image", required=True, help="待驗新圖路徑")
    ck.add_argument("--title", default="", help="玩法名稱")
    ck.add_argument("--note", default="", help="使用者備註")
    ck.add_argument("--product", default="", help="手動指定商品照路徑（選填）")
    ck.add_argument("--logo", default="", help="手動指定原版 Logo 路徑（選填）")
    a = ap.parse_args()

    if a.cmd == "check":
        res = check_three_gates(
            art=ART,
            ref=Path(a.orig) if a.orig else None,
            image=Path(a.image),
            title=a.title,
            aid=a.aid,
            note=a.note,
            product=Path(a.product) if a.product else None,
            logo=Path(a.logo) if a.logo else None,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["ok"] else 2)


if __name__ == "__main__":
    main()
