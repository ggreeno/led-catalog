import streamlit as st
import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont
import io
import json
import base64
from datetime import datetime

# 設定網頁標題與寬版版面
st.set_page_config(
    page_title="舞光 DANCELiGHT LED 電子型錄與掃碼系統",
    page_icon="💡",
    layout="wide"
)

# 自訂 CSS 還原深色導覽列、亮橘色展開列與掃碼高對比卡片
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
    .product-card {
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px;
        background-color: #ffffff;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
        margin-bottom: 14px;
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
    /* 讓展開區塊標題更醒目 */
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

# 預設初始資料
DEFAULT_DATA = {
    "company_name": "福佳企業行",
    "categories": [
        {
            "id": "cat-1",
            "title": "🏬 商業空間照明",
            "products": [
                {
                    "id": "p-101",
                    "name": "磁吸軌道燈系列（泛光/格柵/投射）",
                    "code": "LED-MAG20W",
                    "page": "型錄 P.11-26",
                    "image": "https://unsplash.com",
                    "fav": True
                },
                {
                    "id": "p-102",
                    "name": "柔性軌道燈組",
                    "code": "LED-FLEX15W",
                    "page": "型錄 P.27-32",
                    "image": "https://unsplash.com",
                    "fav": False
                }
            ]
        },
        {
            "id": "cat-2",
            "title": "🌿 戶外照明",
            "products": [
                {
                    "id": "p-201",
                    "name": "舞光感應投射燈ODSEFL30D/65K",
                    "code": "JEODSEFL30",
                    "page": "戶外防水系列",
                    "image": "https://unsplash.com",
                    "fav": True
                }
            ]
        },
        {
            "id": "cat-3",
            "title": "🏠 居家照明",
            "products": [
                {
                    "id": "p-301",
                    "name": "星鑽調光吸頂燈 50W",
                    "code": "LED-CEIL50D",
                    "page": "居家主燈系列",
                    "image": "https://unsplash.com",
                    "fav": False
                }
            ]
        },
        {"id": "cat-4", "title": "🏢 工廠辦公照明", "products": []},
        {"id": "cat-5", "title": "💡 智慧照明", "products": []},
        {"id": "cat-6", "title": "☀️ 光源類照明", "products": []},
        {"id": "cat-7", "title": "🔧 配件產品", "products": []}
    ]
}

# 初始化 Session State
if "catalog" not in st.session_state:
    st.session_state.catalog = json.loads(json.dumps(DEFAULT_DATA))
if "selected_product" not in st.session_state:
    st.session_state.selected_product = None

# 生成高對比、附充足留白 (Quiet Zone) 的 Code 128 條碼圖片
def generate_barcode_image(code_text, company_name, prod_name):
    try:
        CODE128 = barcode.get_barcode_class('code128')
        writer = ImageWriter()
        # 設定高解析度與足夠寬度，避免螢幕掃描糊在一起
        options = {
            'module_width': 0.42,
            'module_height': 18.0,
            'quiet_zone': 8.0,     # 充足左右留白區
            'font_size': 14,
            'text_distance': 6.0,
            'background': 'white',
            'foreground': 'black',
            'write_text': True
        }
        rv = io.BytesIO()
        CODE128(code_text, writer=writer).write(rv, options=options)
        rv.seek(0)
        bar_img = Image.open(rv).convert("RGB")
        return bar_img
    except Exception as e:
        return None

# 將上傳的本機圖片壓縮並轉為 Base64 字串（方便存進 JSON 備份檔）
def image_file_to_base64(uploaded_file):
    img = Image.open(uploaded_file).convert("RGB")
    img.thumbnail((800, 800))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

# 大圖與條碼掃描彈出視窗 (Dialog)
@st.dialog("🔍 產品確認與螢幕條碼掃描", width="large")
def show_scan_dialog(prod, cat_title):
    st.caption(f"分類：{cat_title}")
    col_img, col_bar = st.columns([1.1, 1])

    with col_img:
        if prod.get("image"):
            st.image(prod["image"], use_container_width=True)
        else:
            st.info("此產品尚未上傳圖片")

    with col_bar:
        st.markdown(f"""
        <div style="background:#ffffff; border:2px solid #0f172a; border-radius:10px; padding:18px; text-align:center;">
            <div style="font-size:16px; font-weight:800; color:#000; margin-bottom:6px;">
                {st.session_state.catalog['company_name']}
            </div>
        """, unsafe_allow_html=True)

        bar_img = generate_barcode_image(prod["code"], st.session_state.catalog["company_name"], prod["name"])
        if bar_img:
            st.image(bar_img, use_container_width=True)
        else:
            st.error("條碼生成失敗，請確認料號僅含標準英數字與符號")

        st.markdown(f"""
            <div style="font-size:15px; font-weight:700; color:#111; margin-top:6px;">
                {prod['name']}
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.write("")
        st.code(prod["code"], language=None)
        st.success("💡 **掃碼提示**：請確認電腦輸入法已切換為「英數半形」，並將條碼槍對準上方白底條碼處掃描。")

# --- 頂部標題列 ---
st.markdown(f"""
<div class="main-header">
    <div>
        <div class="brand-badge">{st.session_state.catalog['company_name']} · 舞光 DANCELiGHT</div>
        <div style="font-size:20px; font-weight:800;">LED 電子型錄與掃碼打單系統</div>
    </div>
    <div style="font-size:13px; color:#cbd5e1;">看圖找貨 ➔ 點擊顯示大條碼 ➔ 條碼槍秒刷打單</div>
</div>
""", unsafe_allow_html=True)

# --- 側邊欄：編輯管理與備份還原 ---
with st.sidebar:
    st.header("⚙️ 型錄管理與設定")
    edit_mode = st.toggle("✏️ 開啟編輯模式（新增/更換圖與條碼）", value=False)

    if edit_mode:
        st.divider()
        new_company = st.text_input("標籤抬頭名稱", value=st.session_state.catalog["company_name"])
        if new_company != st.session_state.catalog["company_name"]:
            st.session_state.catalog["company_name"] = new_company

        st.subheader("➕ 新增主分類")
        with st.form("add_cat_form", clear_on_submit=True):
            new_cat_title = st.text_input("分類名稱（可加 Emoji）", placeholder="例如：💡 軌道燈專區")
            if st.form_submit_button("建立分類", use_container_width=True):
                if new_cat_title.strip():
                    st.session_state.catalog["categories"].append({
                        "id": f"cat-{int(datetime.now().timestamp()*1000)}",
                        "title": new_cat_title.strip(),
                        "products": []
                    })
                    st.rerun()

        st.subheader("➕ 新增產品與條碼")
        cat_options = {c["title"]: c["id"] for c in st.session_state.catalog["categories"]}
        if cat_options:
            with st.form("add_prod_form", clear_on_submit=True):
                target_cat_name = st.selectbox("選擇所屬分類", list(cat_options.keys()))
                p_name = st.text_input("產品名稱 / 規格", placeholder="例如：舞光感應投射燈ODSEFL30D/65K")
                p_code = st.text_input("掃碼料號（英數字）", placeholder="例如：JEODSEFL30")
                p_page = st.text_input("型錄頁碼 / 備註（選填）", placeholder="例如：型錄 P.11-26")
                p_img_url = st.text_input("圖片網址（與下方上傳二擇一）", placeholder="https://...")
                p_img_file = st.file_uploader("或直接上傳產品照片", type=["png", "jpg", "jpeg", "webp"])

                if st.form_submit_button("💾 新增產品", type="primary", use_container_width=True):
                    if p_name.strip() and p_code.strip():
                        final_img = p_img_url.strip()
                        if p_img_file is not None:
                            final_img = image_file_to_base64(p_img_file)
                        target_id = cat_options[target_cat_name]
                        for c in st.session_state.catalog["categories"]:
                            if c["id"] == target_id:
                                c["products"].append({
                                    "id": f"p-{int(datetime.now().timestamp()*1000)}",
                                    "name": p_name.strip(),
                                    "code": p_code.strip(),
                                    "page": p_page.strip(),
                                    "image": final_img,
                                    "fav": False
                                })
                        st.success("已成功新增產品！")
                        st.rerun()
                    else:
                        st.error("請務必填寫「產品名稱」與「掃碼料號」！")

    st.divider()
    st.subheader("💾 年度資料備份與還原")
    st.caption("每年更新產品後，請下載備份檔保存；下次開啟或換電腦時直接匯入即可還原。")

    backup_json = json.dumps(st.session_state.catalog, ensure_ascii=False, indent=2)
    st.download_button(
        label="📤 下載型錄備份檔 (.json)",
        data=backup_json,
        file_name=f"電子型錄條碼備份_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        use_container_width=True
    )

    uploaded_backup = st.file_uploader("📥 匯入備份檔還原資料", type=["json"])
    if uploaded_backup is not None:
        if st.button("確認套用此備份檔", use_container_width=True):
            try:
                loaded = json.load(uploaded_backup)
                if "categories" in loaded:
                    st.session_state.catalog = loaded
                    st.success("資料還原成功！")
                    st.rerun()
            except Exception:
                st.error("檔案格式錯誤，請確認為本系統匯出的 .json 檔。")

# --- 主畫面搜尋列 ---
col_search, col_expand = st.columns([4, 1])
with col_search:
    keyword = st.text_input("🔍 搜尋產品（輸入部分字即可，如：投射燈、JEODSEFL30、P.11）", "").strip().lower()
with col_expand:
    st.write("")
    st.write("")
    expand_all = st.checkbox("全部展開", value=True)

# --- 產品卡片渲染函式 ---
def render_product_grid(products, cat_id, cat_title, key_prefix=""):
    cols = st.columns(3)
    for idx, prod in enumerate(products):
        with cols[idx % 3]:
            with st.container(border=True):
                if prod.get("image"):
                    st.image(prod["image"], use_container_width=True)
                else:
                    st.markdown("<div style='height:160px;background:#f1f5f9;display:flex;align-items:center;justify-content:center;color:#94a3b8;border-radius:6px;'>尚無產品圖片</div>", unsafe_allow_html=True)

                st.markdown(f"**{prod['name']}**")
                meta_html = ""
                if prod.get("page"):
                    meta_html += f"<span class='page-tag'>{prod['page']}</span> "
                meta_html += f"<span class='code-tag'>{prod['code']}</span>"
                st.markdown(meta_html, unsafe_allow_html=True)
                st.write("")

                b_col1, b_col2 = st.columns([3, 1])
                with b_col1:
                    if st.button("▌│█│▌ 放大看圖與掃碼", key=f"{key_prefix}_scan_{cat_id}_{prod['id']}", type="primary", use_container_width=True):
                        show_scan_dialog(prod, cat_title)
                with b_col2:
                    star_label = "⭐" if prod.get("fav") else "☆"
                    if st.button(star_label, key=f"{key_prefix}_fav_{cat_id}_{prod['id']}", help="加入/移除常用項目", use_container_width=True):
                        prod["fav"] = not prod.get("fav", False)
                        st.rerun()

                # 編輯模式：可直接更換圖片、修改條碼或刪除
                if edit_mode and key_prefix != "fav":
                    with st.expander("✏️ 更換圖片 / 修改條碼"):
                        new_name = st.text_input("產品名稱", value=prod["name"], key=f"en_{prod['id']}")
                        new_code = st.text_input("掃碼料號", value=prod["code"], key=f"ec_{prod['id']}")
                        new_page = st.text_input("頁碼標籤", value=prod.get("page", ""), key=f"ep_{prod['id']}")
                        new_url = st.text_input("更換圖片網址", value=prod.get("image", ""), key=f"eu_{prod['id']}")
                        new_file = st.file_uploader("或重新上傳照片", type=["png", "jpg", "jpeg", "webp"], key=f"ef_{prod['id']}")

                        c_save, c_del = st.columns(2)
                        with c_save:
                            if st.button("💾 儲存修改", key=f"save_{prod['id']}", use_container_width=True):
                                prod["name"] = new_name.strip()
                                prod["code"] = new_code.strip()
                                prod["page"] = new_page.strip()
                                if new_file is not None:
                                    prod["image"] = image_file_to_base64(new_file)
                                else:
                                    prod["image"] = new_url.strip()
                                st.rerun()
                        with c_del:
                            if st.button("🗑️ 刪除", key=f"del_{prod['id']}", use_container_width=True):
                                for c in st.session_state.catalog["categories"]:
                                    if c["id"] == cat_id:
                                        c["products"] = [p for p in c["products"] if p["id"] != prod["id"]]
                                st.rerun()

# --- 顯示所有主分類 ---
for cat in st.session_state.catalog["categories"]:
    filtered = [
        p for p in cat["products"]
        if not keyword or (
            keyword in p["name"].lower() or
            keyword in p["code"].lower() or
            keyword in p.get("page", "").lower() or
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
                    st.rerun()

        if filtered:
            render_product_grid(filtered, cat["id"], cat["title"], key_prefix="main")
        else:
            st.info("此分類目前尚無產品，請開啟左側「編輯模式」新增產品。")

# --- 底部「常用項目」快速打單區 ---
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
                            st.image(prod["image"], use_container_width=True)
                        st.markdown(f"**{prod['name']}**")
                        st.markdown(f"<span class='code-tag'>{prod['code']}</span>", unsafe_allow_html=True)
                        st.write("")
                        if st.button("▌│█│▌ 放大看圖與掃碼", key=f"fav_scan_{prod['id']}", type="primary", use_container_width=True):
                            show_scan_dialog(prod, c_title)
        else:
            st.caption("點擊任一產品下方的「☆」星號，即可將常用產品收藏至此處快速掃碼。")
