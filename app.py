import streamlit as st
import barcode
from barcode.writer import ImageWriter
from PIL import Image
import io
import json
import re
import base64
import urllib.request
from datetime import datetime

st.set_page_config(
    page_title="舞光 DANCELiGHT LED 電子型錄與掃碼系統",
    page_icon="💡",
    layout="wide"
)

st.markdown("""
<style>
    .main-header {
        background-color: #162238;
        color: white;
        padding: 16px 24px;
        border-radius: 10px;
        margin-bottom: 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
    }
    .brand-badge {
        background: white;
        color: #162238;
        font-weight: 800;
        font-size: 13px;
        padding: 3px 10px;
        border-radius: 4px;
        display: inline-block;
        margin-bottom: 4px;
    }
    .page-tag {
        background: #fff1eb;
        color: #f26522;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 4px;
        display: inline-block;
    }
    .code-tag {
        font-family: monospace;
        font-size: 13px;
        color: #334155;
        background: #f1f5f9;
        padding: 3px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .barcode-ready-tag {
        background: #dcfce7;
        color: #166534;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 4px;
        display: inline-block;
    }
    div[data-testid="stExpander"] details summary {
        background-color: #fff1eb;
        border-radius: 8px;
        font-weight: 700;
        font-size: 16px;
        color: #1e293b;
    }
    div[data-testid="stExpander"] details[open] summary {
        background-color: #f26522 !important;
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)

DEFAULT_DATA = {
    "company_name": "福佳企業行",
    "categories": [
        {
            "id": "cat-commercial",
            "title": "🏬 商業空間照明",
            "products": [
                {
                    "id": "p-demo-1",
                    "name": "磁吸軌道燈",
                    "code": "P11-26",
                    "page": "型錄 P.11-26",
                    "catStart": 11,
                    "catEnd": 26,
                    "aliases": "",
                    "image": "https://netlify.app",
                    "barcode_image": "",
                    "fav": True
                }
            ]
        },
        {"id": "cat-home", "title": "🏠 居家照明", "products": []},
        {"id": "cat-industrial", "title": "🏢 工廠辦公照明", "products": []},
        {"id": "cat-smart", "title": "💡 智慧照明", "products": []},
        {"id": "cat-outdoor", "title": "🌿 戶外照明", "products": []},
        {"id": "cat-bulb", "title": "☀️ 光源類照明", "products": []},
        {"id": "cat-accessory", "title": "🔧 配件產品", "products": []}
    ]
}

if "catalog" not in st.session_state:
    st.session_state.catalog = json.loads(json.dumps(DEFAULT_DATA))

@st.cache_data(show_spinner=False)
def fetch_image_as_base64(url):
    if not url or not url.startswith("http"):
        return url
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://grand-lokum-d0e752.netlify.app/"
            }
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = resp.read()
            b64 = base64.b64encode(data).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return url
def parse_legacy_catalog_json(raw_json):
    scripts = raw_json.get("scripts", [])
    full_script = "\n".join(scripts)
    if "ALL_ITEMS" not in full_script:
        return None

    section_map = {
        "commercial": ("cat-commercial", "🏬 商業空間照明"),
        "home": ("cat-home", "🏠 居家照明"),
        "industrial": ("cat-industrial", "🏢 工廠辦公照明"),
        "smart": ("cat-smart", "💡 智慧照明"),
        "outdoor": ("cat-outdoor", "🌿 戶外照明"),
        "bulb": ("cat-bulb", "☀️ 光源類照明"),
        "accessory": ("cat-accessory", "🔧 配件產品")
    }

    categories_dict = {
        sec: {"id": cid, "title": title, "products": []}
        for sec, (cid, title) in section_map.items()
    }

    items_match = re.search(r"ALL_ITEMS\s*=\s*\[(.*?)\];", full_script, re.DOTALL)
    if not items_match:
        return None

    items_block = items_match.group(1)
    item_pattern = re.finditer(
        r'name:\s*["\'](.*?)["\'].*?section:\s*["\'](.*?)["\'].*?catStart:\s*(\d+).*?catEnd:\s*(\d+)',
        items_block,
        re.DOTALL
    )

    all_parsed_items = []
    for idx, m in enumerate(item_pattern):
        name, sec, c_start, c_end = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        page_str = f"型錄 P.{c_start}" if c_start == c_end else f"型錄 P.{c_start}-{c_end}"
        page_key = str(c_start).zfill(3)
        img_map = raw_json.get("imgMap", {})
        img_url = img_map.get(page_key, f"https://netlify.app{page_key}.jpg")

        prod_obj = {
            "id": f"legacy-{idx}-{c_start}",
            "name": name,
            "code": "",
            "page": page_str,
            "catStart": c_start,
            "catEnd": c_end,
            "aliases": "",
            "image": img_url,
            "barcode_image": "",
            "fav": False
        }
        all_parsed_items.append(prod_obj)
        if sec not in categories_dict:
            categories_dict[sec] = {"id": f"cat-{sec}", "title": f"📁 {sec}", "products": []}
        categories_dict[sec]["products"].append(prod_obj)

    aliases_match = re.search(r"ALIASES\s*=\s*\[(.*?)\];", full_script, re.DOTALL)
    if aliases_match:
        alias_pattern = re.finditer(
            r'name:\s*["\'](.*?)["\'].*?pages:\s*\[([\d,\s]+)\]',
            aliases_match.group(1),
            re.DOTALL
        )
        for am in alias_pattern:
            a_name = am.group(1)
            pages = [int(x.strip()) for x in am.group(2).split(",") if x.strip().isdigit()]
            for p_num in pages:
                for prod in all_parsed_items:
                    if prod["catStart"] <= p_num <= prod["catEnd"]:
                        existing = prod.get("aliases", "")
                        if a_name not in existing:
                            prod["aliases"] = (existing + "、" + a_name).strip("、")

    final_cats = [c for c in categories_dict.values() if len(c["products"]) > 0]
    return {
        "company_name": st.session_state.catalog.get("company_name", "福佳企業行"),
        "categories": final_cats
    }
# 從 GitHub 雲端即時讀取最新 catalog_data.json
def load_from_github_cloud():
    if "GITHUB_TOKEN" in st.secrets and "GITHUB_REPO" in st.secrets:
        try:
            token = st.secrets["GITHUB_TOKEN"]
            repo = st.secrets["GITHUB_REPO"]
            api_url = f"https://github.com{repo}/contents/catalog_data.json"
            req = urllib.request.Request(
                api_url,
                headers={
                    "Authorization": f"token {token}",
                    "Accept": "application/vnd.github.v3.raw",
                    "User-Agent": "Streamlit-Catalog-Load"
                }
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            pass
    import os
    if os.path.exists("catalog_data.json"):
        with open("catalog_data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return None

if "loaded_from_github" not in st.session_state:
    cloud_data = load_from_github_cloud()
    if cloud_data:
        if "scripts" in cloud_data:
            converted = parse_legacy_catalog_json(cloud_data)
            if converted and converted["categories"]:
                st.session_state.catalog = converted
        elif "categories" in cloud_data:
            st.session_state.catalog = cloud_data
    st.session_state.loaded_from_github = True

# 自動將最新資料同步寫回 GitHub 的 catalog_data.json
def sync_to_github():
    if "GITHUB_TOKEN" not in st.secrets or "GITHUB_REPO" not in st.secrets:
        return False, "尚未設定 Streamlit Secrets 雲端鑰匙"
    try:
        token = st.secrets["GITHUB_TOKEN"]
        repo = st.secrets["GITHUB_REPO"]
        api_url = f"https://github.com{repo}/contents/catalog_data.json"
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Streamlit-Catalog-Sync"
        }
        # 先取得舊檔案的 sha 編號（覆蓋更新必須提供 sha）
        sha = None
        try:
            req_get = urllib.request.Request(api_url, headers=headers)
            with urllib.request.urlopen(req_get, timeout=8) as resp:
                info = json.loads(resp.read().decode("utf-8"))
                sha = info.get("sha")
        except Exception:
            pass

        json_str = json.dumps(st.session_state.catalog, ensure_ascii=False, indent=2)
        b64_content = base64.b64encode(json_str.encode("utf-8")).decode("utf-8")
        payload = {
            "message": f"Auto sync catalog {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "content": b64_content
        }
        if sha:
            payload["sha"] = sha

        req_put = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="PUT"
        )
        with urllib.request.urlopen(req_put, timeout=12) as resp:
            if resp.status in (200, 201):
                return True, "✅ 已自動同步至雲端（其他裝置重新整理即可看到）！"
            return False, f"同步失敗狀態碼：{resp.status}"
    except Exception as e:
        return False, f"雲端同步失敗：{e}"



def generate_barcode_image(code_text):
    if not code_text or not code_text.strip():
        return None
    try:
        CODE128 = barcode.get_barcode_class('code128')
        writer = ImageWriter()
        options = {
            'module_width': 0.42,
            'module_height': 18.0,
            'quiet_zone': 8.0,
            'font_size': 14,
            'text_distance': 6.0,
            'background': 'white',
            'foreground': 'black',
            'write_text': True
        }
        rv = io.BytesIO()
        CODE128(code_text.strip(), writer=writer).write(rv, options=options)
        rv.seek(0)
        return Image.open(rv).convert("RGB")
    except Exception:
        return None

def image_file_to_base64(uploaded_file, max_size=900):
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((max_size, max_size))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

@st.dialog("🔍 型錄頁瀏覽與條碼掃描", width="large")
def show_scan_dialog(prod, cat_title):
    st.caption(f"分類：{cat_title} ｜ {prod.get('page', '')}")
    col_img, col_bar = st.columns([1.2, 1])

    with col_img:
        c_start = prod.get("catStart")
        c_end = prod.get("catEnd")
        if c_start and c_end and c_end > c_start:
            selected_page = st.slider(
                "📖 翻閱此系列型錄內頁（頁碼）",
                min_value=int(c_start),
                max_value=int(c_end),
                value=int(c_start),
                key=f"slider_{prod['id']}"
            )
            display_img = f"https://netlify.app{str(selected_page).zfill(3)}.jpg"
            st.image(fetch_image_as_base64(display_img), caption=f"第 {selected_page} 頁", use_container_width=True)
        elif prod.get("image"):
            st.image(fetch_image_as_base64(prod["image"]), use_container_width=True)
        else:
            st.info("此產品尚未上傳圖片")

        if prod.get("aliases"):
            st.caption(f"📌 本系列包含款式：{prod['aliases']}")

    with col_bar:
        st.markdown("#### ▌│█│▌ 專屬掃碼打單區")
        if prod.get("barcode_image"):
            st.markdown("""
            <div style="background:#ffffff; border:2px solid #0f172a; border-radius:10px; padding:14px; text-align:center;">
            """, unsafe_allow_html=True)
            st.image(prod["barcode_image"], use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            if prod.get("code"):
                st.code(prod["code"], language=None)
            st.success("💡 **掃碼提示**：請確認電腦輸入法已切換為「英數半形」，直接對準上方條碼圖片掃描即可。")
        elif prod.get("code"):
            st.markdown(f"""
            <div style="background:#ffffff; border:2px solid #0f172a; border-radius:10px; padding:18px; text-align:center;">
                <div style="font-size:16px; font-weight:800; color:#000; margin-bottom:6px;">
                    {st.session_state.catalog['company_name']}
                </div>
            """, unsafe_allow_html=True)
            bar_img = generate_barcode_image(prod["code"])
            if bar_img:
                st.image(bar_img, use_container_width=True)
            st.markdown(f"""
                <div style="font-size:15px; font-weight:700; color:#111; margin-top:6px;">
                    {prod['name']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.write("")
            st.code(prod["code"], language=None)
            st.success("💡 **掃碼提示**：請確認電腦輸入法已切換為「英數半形」，並將條碼槍對準上方白底條碼處掃描。")
        else:
            st.warning("⚠️ **此項目尚未設定條碼**\n\n請開啟左側「✏️ 編輯模式」，點選此產品下方的「✏️ 編輯圖與條碼」，即可**直接上傳你做好的條碼圖片**（或輸入料號自動生成）。")
st.markdown(f"""
<div class="main-header">
    <div>
        <div class="brand-badge">{st.session_state.catalog['company_name']} · 舞光 DANCELiGHT</div>
        <div style="font-size:20px; font-weight:800;">LED 電子型錄與掃碼打單系統</div>
    </div>
    <div style="font-size:13px; color:#cbd5e1;">看圖找貨 ➔ 點擊開啟大圖與條碼 ➔ 條碼槍秒刷打單</div>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ 型錄管理與資料匯入")
    edit_mode = st.toggle("✏️ 開啟編輯模式（上傳條碼/更換照片）", value=False)

    if edit_mode:
        st.divider()
        new_company = st.text_input("標籤抬頭名稱", value=st.session_state.catalog["company_name"])
        if new_company != st.session_state.catalog["company_name"]:
            st.session_state.catalog["company_name"] = new_company

        st.subheader("➕ 新增主分類")
        with st.form("add_cat_form", clear_on_submit=True):
            new_cat_title = st.text_input("分類名稱", placeholder="例如：💡 軌道燈專區")
            if st.form_submit_button("建立分類", use_container_width=True):
                if new_cat_title.strip():
                    st.session_state.catalog["categories"].append({
                        "id": f"cat-{int(datetime.now().timestamp()*1000)}",
                        "title": new_cat_title.strip(),
                        "products": []
                    })
                    sync_to_github()
                    st.rerun()


        st.subheader("➕ 新增產品與條碼")
        cat_options = {c["title"]: c["id"] for c in st.session_state.catalog["categories"]}
        if cat_options:
            with st.form("add_prod_form", clear_on_submit=True):
                target_cat_name = st.selectbox("選擇所屬分類", list(cat_options.keys()))
                p_name = st.text_input("產品名稱 / 規格", placeholder="例如：舞光感應投射燈ODSEFL30D/65K")
                p_page = st.text_input("型錄頁碼 / 備註（選填）", placeholder="例如：型錄 P.11-26")
                p_img_url = st.text_input("產品圖片網址（與下方上傳二擇一）", placeholder="https://...")
                p_img_file = st.file_uploader("或上傳產品外觀照片", type=["png", "jpg", "jpeg", "webp"])
                st.markdown("---")
                p_barcode_file = st.file_uploader("📤 上傳現成條碼圖片（推薦）", type=["png", "jpg", "jpeg", "webp"])
                p_code = st.text_input("或輸入條碼料號（若未上傳條碼圖則自動生成）", placeholder="例如：JEODSEFL30")

                if st.form_submit_button("💾 新增產品", type="primary", use_container_width=True):
                    if p_name.strip():
                        final_img = p_img_url.strip()
                        if p_img_file is not None:
                            final_img = image_file_to_base64(p_img_file)
                        final_bar_img = ""
                        if p_barcode_file is not None:
                            final_bar_img = image_file_to_base64(p_barcode_file, max_size=700)

                        target_id = cat_options[target_cat_name]
                        for c in st.session_state.catalog["categories"]:
                            if c["id"] == target_id:
                                c["products"].append({
                                    "id": f"p-{int(datetime.now().timestamp()*1000)}",
                                    "name": p_name.strip(),
                                    "code": p_code.strip(),
                                    "page": p_page.strip(),
                                    "aliases": "",
                                    "image": final_img,
                                    "barcode_image": final_bar_img,
                                    "fav": False
                                })
                        st.success("已成功新增產品！")
                        ok, msg = sync_to_github()
                        if ok: st.toast(msg)
                        else: st.warning(msg)
                        st.rerun()

                    else:
                        st.error("請務必填寫「產品名稱」！")

    st.divider()
    if st.button("🔄 立即從雲端同步最新資料", use_container_width=True):
        if "loaded_from_github" in st.session_state:
            del st.session_state["loaded_from_github"]
        st.rerun()


    st.caption("支援直接上傳原網站匯出的 `old_catalog_data.json`，或本系統下載的備份檔。")

    uploaded_backup = st.file_uploader("選擇 .json 檔案", type=["json"])
    if uploaded_backup is not None:
        if st.button("🚀 立即匯入並轉換資料", type="primary", use_container_width=True):
            try:
                loaded = json.load(uploaded_backup)
                if "scripts" in loaded:
                    converted = parse_legacy_catalog_json(loaded)
                    if converted and converted["categories"]:
                        st.session_state.catalog = converted
                        total_p = sum(len(c["products"]) for c in converted["categories"])
                        st.success(f"成功從原網站匯入 {len(converted['categories'])} 大分類、共 {total_p} 項產品系列！")
                        st.rerun()
                    else:
                        st.error("未能解析出產品資料，請確認檔案來源。")
                elif "categories" in loaded:
                    st.session_state.catalog = loaded
                    st.success("備份資料還原成功！")
                    st.rerun()
                else:
                    st.error("無法辨識的 JSON 格式。")
            except Exception as e:
                st.error(f"讀取失敗：{e}")

    st.divider()
    st.subheader("📤 下載最新備份檔")
    st.caption("上傳條碼或更新照片後，請下載備份檔保存。")
    backup_json = json.dumps(st.session_state.catalog, ensure_ascii=False, indent=2)
    st.download_button(
        label="💾 下載型錄條碼備份 (.json)",
        data=backup_json,
        file_name=f"電子型錄條碼備份_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True
    )

col_search, col_expand = st.columns([4, 1])
with col_search:
    keyword = st.text_input("🔍 搜尋產品（支援系列名、單品別名如「晨光」、條碼料號或頁碼）", "").strip().lower()
with col_expand:
    st.write("")
    st.write("")
    expand_all = st.checkbox("全部展開", value=False)

def render_product_grid(products, cat_id, cat_title, key_prefix=""):
    cols = st.columns(3)
    for idx, prod in enumerate(products):
        with cols[idx % 3]:
            with st.container(border=True):
                if prod.get("image"):
                    st.image(fetch_image_as_base64(prod["image"]), use_container_width=True)
                else:
                    st.markdown("<div style='height:140px;background:#f1f5f9;display:flex;align-items:center;justify-content:center;color:#94a3b8;border-radius:6px;'>尚無產品圖片</div>", unsafe_allow_html=True)

                st.markdown(f"**{prod['name']}**")
                meta_html = ""
                if prod.get("page"):
                    meta_html += f"<span class='page-tag'>{prod['page']}</span> "
                if prod.get("barcode_image"):
                    meta_html += "<span class='barcode-ready-tag'>✅ 已附條碼圖</span> "
                elif prod.get("code"):
                    meta_html += f"<span class='code-tag'>{prod['code']}</span>"
                st.markdown(meta_html, unsafe_allow_html=True)

                if prod.get("aliases"):
                    st.caption(f"相關款式：{prod['aliases'][:40]}{'...' if len(prod['aliases']) > 40 else ''}")
                else:
                    st.write("")

                if st.button("🔍 檢視與掃碼", key=f"{key_prefix}_scan_{cat_id}_{prod['id']}", type="primary", use_container_width=True):
                    show_scan_dialog(prod, cat_title)

                star_text = "⭐ 已加入常用" if prod.get("fav") else "☆ 加入常用"
                if st.button(star_text, key=f"{key_prefix}_fav_{cat_id}_{prod['id']}", use_container_width=True):
                    prod["fav"] = not prod.get("fav", False)
                    sync_to_github()
                    st.rerun()


                if edit_mode and key_prefix != "fav":
                    with st.expander("✏️ 編輯圖與條碼"):
                        new_name = st.text_input("產品名稱", value=prod["name"], key=f"en_{prod['id']}")
                        new_page = st.text_input("頁碼標籤", value=prod.get("page", ""), key=f"ep_{prod['id']}")
                        new_url = st.text_input("產品圖片網址", value=prod.get("image", ""), key=f"eu_{prod['id']}")
                        new_file = st.file_uploader("或重新上傳產品照片", type=["png", "jpg", "jpeg", "webp"], key=f"ef_{prod['id']}")
                        st.markdown("---")
                        new_bar_file = st.file_uploader("📤 上傳/更換現成條碼圖片", type=["png", "jpg", "jpeg", "webp"], key=f"ebf_{prod['id']}")
                        new_code = st.text_input("或輸入條碼料號（備用）", value=prod.get("code", ""), key=f"ec_{prod['id']}")

                        if prod.get("barcode_image"):
                            if st.checkbox("移除目前已上傳的條碼圖片", key=f"rm_bar_{prod['id']}"):
                                prod["barcode_image"] = ""

                        c_save, c_del = st.columns(2)
                        with c_save:
                            if st.button("💾 儲存", key=f"save_{prod['id']}", use_container_width=True):
                                prod["name"] = new_name.strip()
                                prod["page"] = new_page.strip()
                                prod["code"] = new_code.strip()
                                if new_file is not None:
                                    prod["image"] = image_file_to_base64(new_file)
                                else:
                                    prod["image"] = new_url.strip()
                                if new_bar_file is not None:
                                    prod["barcode_image"] = image_file_to_base64(new_bar_file, max_size=700)
                                ok, msg = sync_to_github()
                                if ok: st.toast(msg)
                                else: st.warning(msg)
                                st.rerun()
                        with c_del:
                            if st.button("🗑️ 刪除", key=f"del_{prod['id']}", use_container_width=True):
                                for c in st.session_state.catalog["categories"]:
                                    if c["id"] == cat_id:
                                        c["products"] = [p for p in c["products"] if p["id"] != prod["id"]]
                                sync_to_github()        
                                st.rerun()

for cat in st.session_state.catalog["categories"]:
    filtered = [
        p for p in cat["products"]
        if not keyword or (
            keyword in p["name"].lower() or
            keyword in p.get("code", "").lower() or
            keyword in p.get("page", "").lower() or
            keyword in p.get("aliases", "").lower() or
            keyword in cat["title"].lower()
        )
    ]
    if keyword and not filtered:
        continue

    is_open = True if keyword else expand_all
    with st.expander(f"{cat['title']} （{len(filtered)} 項）", expanded=is_open):
        if edit_mode:
            c_title_col, c_del_col = st.columns([4, 1])
            with c_title_col:
                edited_cat_title = st.text_input("修改分類名稱", value=cat["title"], key=f"cat_edit_{cat['id']}")
                if edited_cat_title != cat["title"] and edited_cat_title.strip():
                    cat["title"] = edited_cat_title.strip()
            with c_del_col:
                st.write("")
                st.write("")
                if st.button("🗑️ 刪除此分類", key=f"del_cat_{cat['id']}", use_container_width=True):
                    st.session_state.catalog["categories"] = [c for c in st.session_state.catalog["categories"] if c["id"] != cat["id"]]
                    sync_to_github()
                    st.rerun()


        if filtered:
            render_product_grid(filtered, cat["id"], cat["title"], key_prefix="main")
        else:
            st.info("此分類目前尚無產品，請開啟左側「編輯模式」或匯入舊網站 JSON 檔。")

if not keyword:
    fav_list = []
    for cat in st.session_state.catalog["categories"]:
        for p in cat["products"]:
            if p.get("fav"):
                fav_list.append((p, cat["id"], cat["title"]))

    with st.expander(f"⭐ 常用項目 — 快速打單區（{len(fav_list)} 項）", expanded=len(fav_list) > 0):
        if fav_list:
            cols = st.columns(3)
            for idx, (prod, c_id, c_title) in enumerate(fav_list):
                with cols[idx % 3]:
                    with st.container(border=True):
                        if prod.get("image"):
                            st.image(fetch_image_as_base64(prod["image"]), use_container_width=True)
                        st.markdown(f"**{prod['name']}**")
                        st.write("")
                        if st.button("🔍 檢視與掃碼", key=f"fav_scan_{prod['id']}", type="primary", use_container_width=True):
                            show_scan_dialog(prod, c_title)
        else:
            st.caption("點擊任一產品下方的「☆ 加入常用」，即可將常用產品收藏至此處快速掃碼。")
