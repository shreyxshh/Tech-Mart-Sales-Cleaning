import streamlit as st
import pandas as pd
import numpy as np
import io
import plotly.express as px

# ------------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------------
st.set_page_config(
    page_title="TechMart Data Cleaner",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# STYLING
# ------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"]  {
        font-family: 'Inter', sans-serif;
    }

    .main {
        background: linear-gradient(180deg, #0f0f1a 0%, #14142b 100%);
    }

    .stApp {
        background: radial-gradient(circle at 10% 0%, #1b1b3a 0%, #0f0f1a 55%);
    }

    .hero-title {
        font-family: 'Poppins', sans-serif;
        font-size: 2.6rem;
        font-weight: 700;
        background: linear-gradient(90deg, #7f5af0, #2cb67d, #ff8906);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }

    .hero-subtitle {
        color: #9a9ab5;
        font-size: 1.05rem;
        margin-top: -6px;
    }

    div[data-testid="stMetric"] {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(127,90,240,0.35);
        border-radius: 14px;
        padding: 14px 16px 6px 16px;
        box-shadow: 0 4px 18px rgba(0,0,0,0.25);
    }

    div[data-testid="stMetricLabel"] {
        color: #9a9ab5 !important;
    }

    .section-card {
        background: rgba(255,255,255,0.035);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 16px;
        padding: 20px 22px;
        margin-bottom: 18px;
    }

    .step-badge {
        display: inline-block;
        background: rgba(44,182,125,0.15);
        color: #2cb67d;
        border: 1px solid rgba(44,182,125,0.4);
        border-radius: 999px;
        padding: 2px 12px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 6px;
    }

    .step-badge.skip {
        background: rgba(255,255,255,0.06);
        color: #9a9ab5;
        border: 1px solid rgba(255,255,255,0.15);
    }

    section[data-testid="stSidebar"] {
        background: #12122a;
        border-right: 1px solid rgba(255,255,255,0.06);
    }

    .stButton>button, .stDownloadButton>button {
        border-radius: 10px;
        font-weight: 600;
        border: none;
        background: linear-gradient(90deg, #7f5af0, #6246ea);
        color: white;
        padding: 0.55rem 1.2rem;
        transition: 0.2s;
    }
    .stButton>button:hover, .stDownloadButton>button:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 18px rgba(127,90,240,0.4);
    }

    div[data-baseweb="tab-list"] {
        gap: 4px;
    }
    button[data-baseweb="tab"] {
        border-radius: 10px 10px 0 0;
    }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# HEADER
# ------------------------------------------------------------------
c1, c2 = st.columns([0.08, 0.92])
with c1:
    st.markdown("<div style='font-size:3rem;'>🛒</div>", unsafe_allow_html=True)
with c2:
    st.markdown("<p class='hero-title'>TechMart Data Cleaner</p>", unsafe_allow_html=True)
    st.markdown("<p class='hero-subtitle'>Upload messy sales data → clean it with one click → explore & download</p>", unsafe_allow_html=True)

st.write("")

# ------------------------------------------------------------------
# CLEANING PIPELINE (mirrors the notebook logic, made column-agnostic)
# ------------------------------------------------------------------
def clean_review(review):
    if pd.isna(review):
        return review
    return str(review).split('(')[0].strip()

def run_cleaning(df, options):
    df = df.copy()
    log = []

    # Fill missing Rating with 0
    if options["fill_rating"] and "Rating" in df.columns:
        n_missing = df["Rating"].isna().sum()
        df["Rating"] = df["Rating"].replace(np.nan, 0)
        log.append(f"Filled {n_missing} missing values in **Rating** with 0")

    # Rename Customer_Name -> Customer
    if options["rename_customer"] and "Customer_Name" in df.columns:
        df.rename(columns={"Customer_Name": "Customer"}, inplace=True)
        log.append("Renamed **Customer_Name** → **Customer**")

    # Drop Brand column
    if options["drop_brand"] and "Brand" in df.columns:
        df.drop(columns=["Brand"], inplace=True)
        log.append("Dropped **Brand** column")

    # Create Total_Amount
    if options["total_amount"] and "Price" in df.columns and "Quantity" in df.columns:
        df["Total_Amount"] = df["Price"] * df["Quantity"]
        log.append("Created **Total_Amount** = Price × Quantity")

    # Uppercase Customer
    if options["upper_customer"] and "Customer" in df.columns:
        df["Customer"] = df["Customer"].astype(str).str.upper()
        log.append("Converted **Customer** names to UPPERCASE")

    # Lowercase Product
    if options["lower_product"] and "Product" in df.columns:
        df["Product"] = df["Product"].astype(str).str.lower()
        log.append("Converted **Product** names to lowercase")

    # Clean Review (remove everything after '(')
    if options["clean_review"] and "Review" in df.columns:
        df["Review"] = df["Review"].apply(clean_review)
        log.append("Trimmed **Review** text after '(' characters")

    # Strip extra spaces from Customer
    if options["strip_customer"] and "Customer" in df.columns:
        df["Customer"] = df["Customer"].astype(str).str.strip()
        log.append("Removed extra spaces from **Customer**")

    # Remove duplicates
    if options["dedupe"]:
        n_before = len(df)
        df.drop_duplicates(inplace=True, keep="first")
        n_removed = n_before - len(df)
        log.append(f"Removed **{n_removed}** duplicate row(s)")

    df.reset_index(drop=True, inplace=True)
    return df, log


# ------------------------------------------------------------------
# SIDEBAR — Upload & Options
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📁 Upload Data")
    uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])
    use_sample = st.checkbox("Use a small built-in sample instead", value=False)

    st.markdown("---")
    st.markdown("### ⚙️ Cleaning Steps")
    st.caption("Toggle which steps to apply. Steps auto-skip if the relevant column isn't found.")

    options = {
        "fill_rating": st.checkbox("Fill missing Rating with 0", value=True),
        "rename_customer": st.checkbox("Rename Customer_Name → Customer", value=True),
        "drop_brand": st.checkbox("Drop Brand column", value=True),
        "total_amount": st.checkbox("Create Total_Amount (Price × Quantity)", value=True),
        "upper_customer": st.checkbox("Uppercase Customer names", value=True),
        "lower_product": st.checkbox("Lowercase Product names", value=True),
        "clean_review": st.checkbox("Trim Review text after '('", value=True),
        "strip_customer": st.checkbox("Strip extra spaces from Customer", value=True),
        "dedupe": st.checkbox("Remove duplicate rows", value=True),
    }

    st.markdown("---")
    st.caption("Built for the TechMart Sales pandas/numpy cleaning pipeline 🧹")


def get_sample_df():
    data = {
        "Customer_Name": ["  Aman Verma", "Riya Singh  ", "Aman Verma", "Kabir Khan", "Priya  "],
        "Product": ["Laptop", "Mouse", "Laptop", "Keyboard", "Monitor"],
        "Brand": ["Dell", "Logitech", "Dell", "HP", "Samsung"],
        "Category": ["Electronics", "Accessories", "Electronics", "Accessories", "Electronics"],
        "Price": [55000, 799, 55000, 1200, 15000],
        "Quantity": [1, 2, 1, 1, 1],
        "Rating": [4.5, np.nan, 4.5, 3.8, np.nan],
        "City": ["Bhopal", "Indore", "Bhopal", "Delhi", "Mumbai"],
        "Payment_Mode": ["UPI", "Card", "UPI", "Cash", "Card"],
        "Delivery_Status": ["Delivered", "Pending", "Delivered", "Delivered", "Cancelled"],
        "Review": ["Good product (verified)", "Average (unverified)", "Good product (verified)", "Not bad", "Excellent (top pick)"],
    }
    return pd.DataFrame(data)


# ------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------
raw_df = None
if uploaded_file is not None:
    try:
        raw_df = pd.read_csv(uploaded_file)
    except Exception as e:
        st.error(f"Couldn't read that file: {e}")
elif use_sample:
    raw_df = get_sample_df()

if raw_df is None:
    st.info("👈 Upload a CSV file from the sidebar (or check **'Use a small built-in sample'**) to get started.")

    st.write("")
    st.markdown("### 👀 Here's a taste of what you'll get")
    st.caption("Demo visuals below use sample data — upload your own file to replace them with your real insights.")

    demo_df = get_sample_df()
    demo_df["Rating_filled"] = demo_df["Rating"].fillna(0)

    d1, d2, d3 = st.columns(3)
    with d1:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Sales by City")
        fig_d1 = px.bar(demo_df, x="City", y="Price", color="City",
                         color_discrete_sequence=px.colors.qualitative.Prism)
        fig_d1.update_layout(template="plotly_dark", showlegend=False, height=280,
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                              margin=dict(t=10, b=10, l=10, r=10))
        st.plotly_chart(fig_d1, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with d2:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Category Mix")
        fig_d2 = px.pie(demo_df, names="Category", hole=0.55,
                         color_discrete_sequence=px.colors.qualitative.Prism)
        fig_d2.update_layout(template="plotly_dark", height=280,
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                              margin=dict(t=10, b=10, l=10, r=10))
        st.plotly_chart(fig_d2, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with d3:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Ratings Before Cleaning")
        fig_d3 = px.bar(demo_df, x="Customer_Name", y="Rating_filled", color="Rating_filled",
                         color_continuous_scale=px.colors.sequential.Purp)
        fig_d3.update_layout(template="plotly_dark", showlegend=False, height=280,
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                              margin=dict(t=10, b=10, l=10, r=10), coloraxis_showscale=False)
        st.plotly_chart(fig_d3, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    f1, f2, f3, f4 = st.columns(4)
    f1.markdown("🧹 **Auto-cleaning**<br><span style='color:#9a9ab5;'>Missing values, duplicates, text formatting — handled instantly</span>", unsafe_allow_html=True)
    f2.markdown("📊 **Visual insights**<br><span style='color:#9a9ab5;'>Interactive charts for categories, cities & delivery status</span>", unsafe_allow_html=True)
    f3.markdown("🔍 **Before/After view**<br><span style='color:#9a9ab5;'>Compare raw vs cleaned data side by side</span>", unsafe_allow_html=True)
    f4.markdown("⬇️ **One-click export**<br><span style='color:#9a9ab5;'>Download cleaned data as CSV or TXT</span>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.stop()

# ------------------------------------------------------------------
# RUN CLEANING
# ------------------------------------------------------------------
cleaned_df, log = run_cleaning(raw_df, options)

# ------------------------------------------------------------------
# TOP METRICS
# ------------------------------------------------------------------
m1, m2, m3, m4 = st.columns(4)
m1.metric("Rows (raw → clean)", f"{len(raw_df)} → {len(cleaned_df)}")
m2.metric("Columns", len(cleaned_df.columns))
dup_removed = len(raw_df) - len(raw_df.drop_duplicates())
m3.metric("Duplicates found", dup_removed)
missing_total = int(raw_df.isna().sum().sum())
m4.metric("Missing values (raw)", missing_total)

st.write("")

# ------------------------------------------------------------------
# TABS
# ------------------------------------------------------------------
tab_overview, tab_clean_viz, tab_compare, tab_explore, tab_download = st.tabs(
    ["✨ Cleaning Summary", "🧪 Cleaning Visualized", "🔍 Before / After", "📊 Explore", "⬇️ Download"]
)

with tab_overview:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("#### What was done")
    if log:
        for step in log:
            st.markdown(f"<span class='step-badge'>✓ applied</span> {step}", unsafe_allow_html=True)
    else:
        st.write("No cleaning steps were applicable to this dataset.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("#### Column data types")
    dtype_df = pd.DataFrame({
        "Column": cleaned_df.columns,
        "Type": cleaned_df.dtypes.astype(str).values,
        "Missing values": cleaned_df.isna().sum().values,
    })
    st.dataframe(dtype_df, use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

with tab_clean_viz:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("#### Impact of cleaning, at a glance")
    st.caption("Every chart below compares the raw upload against the cleaned output.")
    st.markdown("</div>", unsafe_allow_html=True)

    v1, v2 = st.columns(2)

    with v1:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Row count: Raw vs Cleaned")
        rows_df = pd.DataFrame({
            "Stage": ["Raw", "Cleaned"],
            "Rows": [len(raw_df), len(cleaned_df)]
        })
        fig_rows = px.bar(rows_df, x="Stage", y="Rows", color="Stage", text="Rows",
                           color_discrete_map={"Raw": "#ff8906", "Cleaned": "#2cb67d"})
        fig_rows.update_traces(textposition="outside")
        fig_rows.update_layout(template="plotly_dark", showlegend=False, height=320,
                                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_rows, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with v2:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Duplicate rows removed")
        n_dupes = len(raw_df) - len(raw_df.drop_duplicates())
        n_unique = len(raw_df) - n_dupes
        dupe_df = pd.DataFrame({
            "Type": ["Unique rows", "Duplicate rows removed"],
            "Count": [n_unique, n_dupes]
        })
        fig_dupe = px.pie(dupe_df, names="Type", values="Count", hole=0.55,
                           color="Type",
                           color_discrete_map={"Unique rows": "#2cb67d", "Duplicate rows removed": "#ef4565"})
        fig_dupe.update_layout(template="plotly_dark", height=320,
                                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_dupe, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("##### Missing values per column: before vs after")
    missing_raw = raw_df.isna().sum()
    missing_clean_cols = {}
    for col in raw_df.columns:
        mapped_col = "Customer" if (col == "Customer_Name" and "Customer" in cleaned_df.columns) else col
        if mapped_col in cleaned_df.columns:
            missing_clean_cols[col] = cleaned_df[mapped_col].isna().sum()
        else:
            missing_clean_cols[col] = np.nan  # column removed (e.g. Brand)

    missing_compare = pd.DataFrame({
        "Column": raw_df.columns,
        "Missing (Raw)": missing_raw.values,
        "Missing (Cleaned)": [missing_clean_cols[c] for c in raw_df.columns],
    })
    missing_melt = missing_compare.melt(id_vars="Column", var_name="Stage", value_name="Missing")
    missing_melt = missing_melt[missing_melt["Missing"].notna()]
    missing_melt = missing_melt[missing_melt["Missing"] > 0] if missing_melt["Missing"].sum() > 0 else missing_melt

    if len(missing_melt) > 0:
        fig_missing = px.bar(missing_melt, x="Column", y="Missing", color="Stage", barmode="group",
                              color_discrete_map={"Missing (Raw)": "#ff8906", "Missing (Cleaned)": "#2cb67d"})
        fig_missing.update_layout(template="plotly_dark", height=340,
                                   plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_missing, use_container_width=True)
    else:
        st.success("No missing values found in this dataset — nothing to fix here! 🎉")
    st.markdown("</div>", unsafe_allow_html=True)

    cv1, cv2 = st.columns(2)
    with cv1:
        if "Customer" in cleaned_df.columns:
            st.markdown("<div class='section-card'>", unsafe_allow_html=True)
            st.markdown("##### Customer text: Raw vs Cleaned (sample)")
            src_col = "Customer_Name" if "Customer_Name" in raw_df.columns else ("Customer" if "Customer" in raw_df.columns else None)
            if src_col:
                sample_n = min(8, len(cleaned_df))
                txt_compare = pd.DataFrame({
                    "Raw": raw_df[src_col].astype(str).head(sample_n).values,
                    "Cleaned": cleaned_df["Customer"].astype(str).head(sample_n).values,
                })
                st.dataframe(txt_compare, use_container_width=True, hide_index=True)
            st.markdown("</div>", unsafe_allow_html=True)

    with cv2:
        if "Total_Amount" in cleaned_df.columns:
            st.markdown("<div class='section-card'>", unsafe_allow_html=True)
            st.markdown("##### New column: Total_Amount distribution")
            fig_total = px.histogram(cleaned_df, x="Total_Amount", nbins=20,
                                      color_discrete_sequence=["#7f5af0"])
            fig_total.update_layout(template="plotly_dark", height=300,
                                     plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_total, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("##### Columns removed / added")
    raw_cols = set(raw_df.columns)
    clean_cols = set(cleaned_df.columns)
    removed_cols = raw_cols - clean_cols
    added_cols = clean_cols - raw_cols
    cc1, cc2 = st.columns(2)
    with cc1:
        st.markdown("**🗑️ Removed**")
        if removed_cols:
            for c in removed_cols:
                st.markdown(f"<span class='step-badge' style='background:rgba(239,69,101,0.15); color:#ef4565; border-color:rgba(239,69,101,0.4);'>{c}</span>", unsafe_allow_html=True)
        else:
            st.caption("None")
    with cc2:
        st.markdown("**✨ Added**")
        if added_cols:
            for c in added_cols:
                st.markdown(f"<span class='step-badge'>{c}</span>", unsafe_allow_html=True)
        else:
            st.caption("None")
    st.markdown("</div>", unsafe_allow_html=True)

with tab_compare:
    left, right = st.columns(2)
    with left:
        st.markdown("##### 🟠 Raw Data (first 15 rows)")
        st.dataframe(raw_df.head(15), use_container_width=True, height=420)
    with right:
        st.markdown("##### 🟢 Cleaned Data (first 15 rows)")
        st.dataframe(cleaned_df.head(15), use_container_width=True, height=420)

with tab_explore:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("#### Filter the cleaned data")

    filter_cols = st.columns(3)
    filtered_df = cleaned_df.copy()

    candidate_filters = [c for c in ["Category", "City", "Payment_Mode", "Delivery_Status"] if c in cleaned_df.columns]
    for i, col in enumerate(candidate_filters[:3]):
        with filter_cols[i % 3]:
            vals = st.multiselect(f"{col}", sorted(cleaned_df[col].dropna().unique().tolist()))
            if vals:
                filtered_df = filtered_df[filtered_df[col].isin(vals)]

    st.dataframe(filtered_df, use_container_width=True, height=350)
    st.markdown("</div>", unsafe_allow_html=True)

    chart_cols = st.columns(2)

    with chart_cols[0]:
        if "Category" in cleaned_df.columns:
            st.markdown("<div class='section-card'>", unsafe_allow_html=True)
            st.markdown("##### Orders by Category")
            cat_counts = filtered_df["Category"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Count"]
            fig = px.bar(cat_counts, x="Category", y="Count", color="Category",
                         color_discrete_sequence=px.colors.qualitative.Prism)
            fig.update_layout(template="plotly_dark", showlegend=False,
                               plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    with chart_cols[1]:
        if "Delivery_Status" in cleaned_df.columns:
            st.markdown("<div class='section-card'>", unsafe_allow_html=True)
            st.markdown("##### Delivery Status Breakdown")
            status_counts = filtered_df["Delivery_Status"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            fig2 = px.pie(status_counts, names="Status", values="Count", hole=0.5,
                          color_discrete_sequence=px.colors.qualitative.Prism)
            fig2.update_layout(template="plotly_dark",
                                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if "Total_Amount" in cleaned_df.columns and "City" in cleaned_df.columns:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("##### Total Sales by City")
        city_sales = filtered_df.groupby("City")["Total_Amount"].sum().sort_values(ascending=False).reset_index()
        fig3 = px.bar(city_sales, x="City", y="Total_Amount", color="City",
                      color_discrete_sequence=px.colors.qualitative.Prism)
        fig3.update_layout(template="plotly_dark", showlegend=False,
                            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig3, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

with tab_download:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("#### Download your cleaned file")
    st.write(f"Final shape: **{cleaned_df.shape[0]} rows × {cleaned_df.shape[1]} columns**")

    csv_buffer = io.StringIO()
    cleaned_df.to_csv(csv_buffer, index=False)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")

    txt_buffer = io.StringIO()
    txt_buffer.write(cleaned_df.to_string(index=False))
    txt_bytes = txt_buffer.getvalue().encode("utf-8")

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            label="⬇️ Download as CSV",
            data=csv_bytes,
            file_name="Cleaned_TechMart.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            label="⬇️ Download as TXT",
            data=txt_bytes,
            file_name="Cleaned_TechMart.txt",
            mime="text/plain",
            use_container_width=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)
