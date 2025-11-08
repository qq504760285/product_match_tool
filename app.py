import sys  #
import streamlit as st
import pandas as pd
import json
import io
import math
import os
import re
from datetime import datetime

# =====================================================
# 🔧 Streamlit 兼容性处理
# =====================================================
if not hasattr(st, "data_editor") and hasattr(st, "experimental_data_editor"):
    st.data_editor = st.experimental_data_editor
if not hasattr(st, "rerun") and hasattr(st, "experimental_rerun"):
    st.rerun = st.experimental_rerun

# =====================================================
# ⚙️ 页面配置
# =====================================================
st.set_page_config(page_title="商品匹配人工确认工具", layout="wide")
st.title("🧩 商品匹配人工确认工具（v8.4）")

DEFAULT_XLSX = "/mnt/data/匹配结果_万达-mini-商品列表_全部_美迪珂尔商品列表_20251106_2349.xlsx"

# =====================================================
# 📂 文件上传
# =====================================================
uploaded_file = st.file_uploader("上传 Excel 文件（.xlsx）", type=["xlsx"])
use_default = False
if uploaded_file is None and os.path.exists(DEFAULT_XLSX):
    if st.checkbox("使用默认 Excel 文件", value=False):
        use_default = True

if uploaded_file is None and not use_default:
    st.warning("请上传一个 Excel 文件或选择默认文件。")
    st.stop()

# =====================================================
# 📖 读取 Excel
# =====================================================
try:
    if use_default:
        df = pd.read_excel(DEFAULT_XLSX, dtype=str)
        source_name = os.path.basename(DEFAULT_XLSX)
    else:
        df = pd.read_excel(uploaded_file, dtype=str)
        source_name = uploaded_file.name
    df.fillna("", inplace=True)
except Exception as e:
    st.error(f"读取 Excel 失败：{e}")
    st.stop()

# =====================================================
# 💾 状态文件名
# =====================================================
def safe_filename(name: str) -> str:
    base = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff_-]+", "_", name)
    return base.strip("_")

json_basename = safe_filename(os.path.splitext(source_name)[0])
PERSIST_FILE = f"match_results_{json_basename}.json"

def load_persist():
    if os.path.exists(PERSIST_FILE):
        try:
            with open(PERSIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_persist(data):
    with open(PERSIST_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

persist = load_persist()

if "status" not in df.columns:
    df["status"] = "未处理"

for i in range(len(df)):
    rid = str(i)
    if rid in persist:
        df.at[i, "status"] = persist[rid]

# =====================================================
# 🧾 字段识别
# =====================================================
a_cols = [c for c in df.columns if c.endswith("_A")]
b_cols = [c for c in df.columns if c.endswith("_B")]
img_a_col = next((c for c in a_cols if "图" in c or "image" in c.lower()), None)
img_b_col = next((c for c in b_cols if "图" in c or "image" in c.lower()), None)
score_col = next((c for c in df.columns if any(k in c.lower() for k in ["得分", "score"])), None)
source_col = next((c for c in df.columns if any(k in c.lower() for k in ["来源", "source"])), None)

if "status_updates" not in st.session_state:
    st.session_state.status_updates = persist.copy()

# =====================================================
# 🎚️ 筛选
# =====================================================
st.sidebar.header("筛选与分页")
filter_status = st.sidebar.selectbox("筛选状态", ["全部", "匹配成功", "匹配失败", "未处理"], index=0)

df["status"] = df.index.map(lambda i: st.session_state.status_updates.get(str(i), df.at[i, "status"]))
df_filtered = df if filter_status == "全部" else df[df["status"] == filter_status]

ROWS_PER_PAGE = st.sidebar.number_input("每页显示商品对数", min_value=5, max_value=30, value=10, step=5)
total_pages = max(1, math.ceil(len(df_filtered) / ROWS_PER_PAGE))
page = st.sidebar.number_input("页码", min_value=1, max_value=total_pages, value=1, step=1)

start_idx = (page - 1) * ROWS_PER_PAGE
end_idx = start_idx + ROWS_PER_PAGE
page_df = df_filtered.iloc[start_idx:end_idx]

st.caption(f"当前筛选：{filter_status} | 第 {page}/{total_pages} 页 | 当前显示 {len(page_df)} 对商品")

# =====================================================
# 🖼️ 展示商品对比（带图片 + 按钮）
# =====================================================
for i, row in page_df.iterrows():
    cols = st.columns([3, 3, 2])

    with cols[0]:
        st.markdown("**🅰️ 店铺A 商品信息**")
        if img_a_col and row[img_a_col]:
            with st.popover(f"🖼️ 预览图（A）"):
                st.image(row[img_a_col], use_container_width=True)
            st.image(row[img_a_col], width=100)
        for c in a_cols:
            if c != img_a_col:
                st.markdown(f"<b>{c}</b>：{row[c]}", unsafe_allow_html=True)

    with cols[1]:
        st.markdown("**🅱️ 店铺B 商品信息**")
        if img_b_col and row[img_b_col]:
            with st.popover(f"🖼️ 预览图（B）"):
                st.image(row[img_b_col], use_container_width=True)
            st.image(row[img_b_col], width=100)
        for c in b_cols:
            if c != img_b_col:
                st.markdown(f"<b>{c}</b>：{row[c]}", unsafe_allow_html=True)

    with cols[2]:
        st.markdown(f"**当前状态：** {row['status']}")
        if score_col:
            st.markdown(f"📊 匹配得分：{row[score_col]}")
        if source_col:
            st.markdown(f"🔗 匹配来源：{row[source_col]}")

        current_status = row["status"]
        if current_status == "匹配成功":
            st.button("✅ 已操作 - 匹配成功", key=f"succ_done_{i}", disabled=True)
        elif current_status == "匹配失败":
            st.button("❌ 已操作 - 匹配失败", key=f"fail_done_{i}", disabled=True)
        else:
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✅ 匹配成功", key=f"succ_{i}"):
                    st.session_state.status_updates[str(i)] = "匹配成功"
                    persist[str(i)] = "匹配成功"
                    save_persist(persist)
                    st.toast(f"第 {i+1} 行已标记为匹配成功 ✅")
                    st.rerun()
            with c2:
                if st.button("❌ 匹配失败", key=f"fail_{i}"):
                    st.session_state.status_updates[str(i)] = "匹配失败"
                    persist[str(i)] = "匹配失败"
                    save_persist(persist)
                    st.toast(f"第 {i+1} 行已标记为匹配失败 ❌")
                    st.rerun()
    st.markdown("---")

# =====================================================
# 📤 导出
# =====================================================
@st.cache_data(show_spinner=False)
def make_excel_bytes(matched_df, unmatched_df, a_cols, b_cols):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        if not matched_df.empty:
            matched_df.to_excel(writer, index=False, sheet_name="匹配成功")
        if not unmatched_df.empty:
            unmatched_df.to_excel(writer, index=False, sheet_name="元数据")
            unmatched_df[a_cols].to_excel(writer, index=False, sheet_name="店铺A")
            unmatched_df[b_cols].to_excel(writer, index=False, sheet_name="店铺B")
    out.seek(0)
    return out

st.write("---")
st.subheader("📤 导出结果")

matched_df = df[df["status"] == "匹配成功"]
unmatched_df = df[df["status"] != "匹配成功"]

if not matched_df.empty or not unmatched_df.empty:
    excel_bytes = make_excel_bytes(matched_df, unmatched_df, a_cols, b_cols)
    fname = f"匹配结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    st.download_button("📁 下载结果文件", excel_bytes, file_name=fname)
else:
    st.caption("暂无可导出的数据。")

st.caption(f"🗂️ 状态记录文件：{PERSIST_FILE}")