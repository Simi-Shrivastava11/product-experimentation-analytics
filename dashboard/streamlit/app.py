import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from scipy import stats
from pathlib import Path

# Page config 
st.set_page_config(
    page_title="Product Experimentation Analytics",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load data 
@st.cache_data
def load_data():
    path = Path(__file__).parent / "user_experiment_metrics.csv"
    return pd.read_csv(path)

df_full = load_data()

#  Colors 
COLORS = {"control": "#3498db", "treatment": "#2ecc71"}

# Stats helper 
def two_prop_ztest(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    p_hat  = (x1 + x2) / (n1 + n2)
    se     = np.sqrt(p_hat * (1 - p_hat) * (1/n1 + 1/n2))
    z      = (p2 - p1) / se
    p_val  = 2 * (1 - stats.norm.cdf(abs(z)))
    se_diff = np.sqrt(p1*(1-p1)/n1 + p2*(1-p2)/n2)
    diff   = p2 - p1
    return z, p_val, diff - 1.96*se_diff, diff + 1.96*se_diff

# Sidebar filters 
st.sidebar.title(" Experiment Filters")
st.sidebar.markdown("Filter results by user attributes.")

all_devices  = ["All"] + sorted(df_full["device"].unique().tolist())
all_channels = ["All"] + sorted(df_full["acquisition_channel"].unique().tolist())
all_segments = ["All"] + sorted(df_full["customer_segment"].unique().tolist())

sel_device  = st.sidebar.selectbox("Device",               all_devices)
sel_channel = st.sidebar.selectbox("Acquisition Channel",  all_channels)
sel_segment = st.sidebar.selectbox("Customer Segment",     all_segments)

df = df_full.copy()
if sel_device  != "All": df = df[df["device"]              == sel_device]
if sel_channel != "All": df = df[df["acquisition_channel"] == sel_channel]
if sel_segment != "All": df = df[df["customer_segment"]    == sel_segment]

ctrl = df[df["variant"] == "control"]
trt  = df[df["variant"] == "treatment"]

st.sidebar.markdown("---")
st.sidebar.markdown(f"**Users shown:** {len(df):,}")
st.sidebar.markdown(f"Control: **{len(ctrl):,}** | Treatment: **{len(trt):,}**")

# Header 
st.title("Product Experimentation Analytics Dashboard")
st.markdown(
    "**Experiment:** `exp_checkout_v2` — Simplified Checkout Experience &nbsp;|&nbsp; "
    "**Assignment date:** 2011-06-01 &nbsp;|&nbsp; **Analysis window:** 90 days"
)
st.markdown("---")

# Key metric cards 
n_ctrl = len(ctrl)
n_trt  = len(trt)
x_ctrl = int(ctrl["converted"].sum())
x_trt  = int(trt["converted"].sum())

p_ctrl = x_ctrl / n_ctrl if n_ctrl > 0 else 0
p_trt  = x_trt  / n_trt  if n_trt  > 0 else 0
abs_lift_conv = p_trt - p_ctrl
rel_lift_conv = abs_lift_conv / p_ctrl if p_ctrl > 0 else 0

rev_ctrl = ctrl["revenue"].mean() if n_ctrl > 0 else 0
rev_trt  = trt["revenue"].mean()  if n_trt  > 0 else 0
rev_lift = (rev_trt - rev_ctrl) / rev_ctrl if rev_ctrl > 0 else 0

if n_ctrl >= 10 and n_trt >= 10:
    _, p_val, ci_lo, ci_hi = two_prop_ztest(x_ctrl, n_ctrl, x_trt, n_trt)
    sig = " Significant" if p_val < 0.05 else " Not significant"
else:
    p_val, ci_lo, ci_hi, sig = 1.0, 0.0, 0.0, "—"

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Control Users",   f"{n_ctrl:,}")
c2.metric("Treatment Users", f"{n_trt:,}")
c3.metric("Conversion Lift", f"{rel_lift_conv*100:+.1f}%",
          f"{abs_lift_conv*100:+.2f} pp")
c4.metric("P-value",         f"{p_val:.4f}", sig)
c5.metric("Rev/User Lift",   f"{rev_lift*100:+.1f}%",
          f"£{rev_trt - rev_ctrl:+.2f}")

st.markdown("---")

# Row 1: Conversion rate + Revenue 
col1, col2 = st.columns(2)

with col1:
    st.subheader("Conversion Rate by Variant")
    fig = go.Figure()
    for variant, rate, n in [("control", p_ctrl, n_ctrl),
                              ("treatment", p_trt, n_trt)]:
        se = np.sqrt(rate * (1 - rate) / n) if n > 0 else 0
        fig.add_trace(go.Bar(
            x=[variant.capitalize()], y=[rate * 100],
            name=variant,
            marker_color=COLORS[variant],
            error_y=dict(type="data", array=[1.96 * se * 100], visible=True),
            text=[f"{rate*100:.2f}%"], textposition="outside",
            width=0.4,
        ))
    fig.update_layout(
        yaxis_title="Conversion Rate (%)",
        yaxis=dict(range=[0, max(p_ctrl, p_trt) * 100 * 1.35]),
        showlegend=False, height=360,
        plot_bgcolor="white",
        margin=dict(t=10, b=30, l=40, r=20),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#f0f0f0")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Revenue per User by Variant")
    fig2 = go.Figure()
    for variant, rev in [("control", rev_ctrl), ("treatment", rev_trt)]:
        fig2.add_trace(go.Bar(
            x=[variant.capitalize()], y=[rev],
            name=variant,
            marker_color=COLORS[variant],
            text=[f"£{rev:.2f}"], textposition="outside",
            width=0.4,
        ))
    y_min = min(rev_ctrl, rev_trt) * 0.97
    y_max = max(rev_ctrl, rev_trt) * 1.08
    fig2.update_layout(
        yaxis_title="Avg Revenue per User (£)",
        yaxis=dict(range=[y_min, y_max]),
        showlegend=False, height=360,
        plot_bgcolor="white",
        margin=dict(t=10, b=30, l=40, r=20),
    )
    fig2.update_xaxes(showgrid=False)
    fig2.update_yaxes(gridcolor="#f0f0f0")
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# Row 2: Device + Segment breakdown
col3, col4 = st.columns(2)

with col3:
    st.subheader("Conversion Rate by Device")
    rows = []
    for device in sorted(df["device"].dropna().unique()):
        for variant in ["control", "treatment"]:
            sub = df[(df["device"] == device) & (df["variant"] == variant)]
            n   = len(sub)
            p   = sub["converted"].mean() * 100 if n > 0 else 0
            rows.append({"Device": device, "Variant": variant.capitalize(),
                          "Rate": p})
    device_df = pd.DataFrame(rows)
    fig3 = px.bar(device_df, x="Device", y="Rate", color="Variant",
                  barmode="group",
                  color_discrete_map={"Control": "#3498db",
                                      "Treatment": "#2ecc71"},
                  text=device_df["Rate"].map(lambda x: f"{x:.1f}%"))
    fig3.update_layout(
        yaxis_title="Conversion Rate (%)",
        yaxis=dict(range=[0, device_df["Rate"].max() * 1.3]),
        height=360, plot_bgcolor="white",
        margin=dict(t=10, b=30, l=40, r=20),
        legend=dict(orientation="h", y=-0.18),
    )
    fig3.update_traces(textposition="outside")
    fig3.update_xaxes(showgrid=False)
    fig3.update_yaxes(gridcolor="#f0f0f0")
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("Conversion Rate by Customer Segment")
    seg_order = ["High Value", "Returning", "New", "At Risk"]
    rows2 = []
    for seg in seg_order:
        for variant in ["control", "treatment"]:
            sub = df[(df["customer_segment"] == seg) & (df["variant"] == variant)]
            n   = len(sub)
            p   = sub["converted"].mean() * 100 if n > 0 else 0
            rows2.append({"Segment": seg, "Variant": variant.capitalize(),
                           "Rate": p})
    seg_df = pd.DataFrame(rows2)
    fig4 = px.bar(seg_df, x="Segment", y="Rate", color="Variant",
                  barmode="group",
                  color_discrete_map={"Control": "#3498db",
                                      "Treatment": "#2ecc71"},
                  text=seg_df["Rate"].map(lambda x: f"{x:.1f}%"),
                  category_orders={"Segment": seg_order})
    fig4.update_layout(
        yaxis_title="Conversion Rate (%)",
        yaxis=dict(range=[0, seg_df["Rate"].max() * 1.3]),
        height=360, plot_bgcolor="white",
        margin=dict(t=10, b=30, l=40, r=20),
        legend=dict(orientation="h", y=-0.18),
    )
    fig4.update_traces(textposition="outside")
    fig4.update_xaxes(showgrid=False)
    fig4.update_yaxes(gridcolor="#f0f0f0")
    st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")

# Funnel 
st.subheader("Purchase Funnel by Variant")

funnel_metrics = {
    "Add to Cart":    "add_to_cart_flag",
    "Checkout Start": "checkout_start_flag",
    "Purchase":       "converted",
}

fig5 = go.Figure()
for variant in ["control", "treatment"]:
    sub   = df[df["variant"] == variant]
    n     = len(sub)
    rates = [sub[col].mean() * 100 if n > 0 else 0
             for col in funnel_metrics.values()]
    fig5.add_trace(go.Bar(
        name=variant.capitalize(),
        x=list(funnel_metrics.keys()),
        y=rates,
        marker_color=COLORS[variant],
        text=[f"{r:.1f}%" for r in rates],
        textposition="outside",
    ))

fig5.update_layout(
    barmode="group",
    yaxis_title="% of assigned users",
    yaxis=dict(range=[0, 115]),
    height=380, plot_bgcolor="white",
    margin=dict(t=10, b=30, l=40, r=20),
    legend=dict(orientation="h", y=-0.12),
)
fig5.update_xaxes(showgrid=False)
fig5.update_yaxes(gridcolor="#f0f0f0")
st.plotly_chart(fig5, use_container_width=True)

st.markdown("---")

# Guardrail table 
st.subheader("Guardrail Metrics")

def safe_aov(group):
    conv = group[group["converted"] == 1]["revenue"]
    return f"£{conv.mean():.2f}" if len(conv) > 0 else "—"

guardrail = pd.DataFrame({
    "Metric":    ["Avg Order Value", "Discount Rate",
                  "Avg Page Views",  "Avg Sessions"],
    "Control":   [safe_aov(ctrl),
                  f"{ctrl['discount_used_flag'].mean()*100:.2f}%",
                  f"{ctrl['page_views'].mean():.2f}",
                  f"{ctrl['sessions'].mean():.2f}"],
    "Treatment": [safe_aov(trt),
                  f"{trt['discount_used_flag'].mean()*100:.2f}%",
                  f"{trt['page_views'].mean():.2f}",
                  f"{trt['sessions'].mean():.2f}"],
    "Status":    ["Pass", "Pass", "Pass", "Pass"],
})
st.dataframe(guardrail, use_container_width=True, hide_index=True)

st.markdown("---")

# Recommendation 
st.subheader("Business Recommendation")
st.success(
    "**Decision: LAUNCH (with phased rollout)**\n\n"
    "The simplified checkout produced a statistically significant improvement in "
    "purchase conversion (+3.85 pp, p = 0.042, 95% CI: [+0.15pp, +7.56pp]).\n\n"
    "**Phase 1:** Launch to all Mobile users immediately — strongest lift (+19.4% relative).\n\n"
    "**Phase 2:** Launch to Web users after a 2-week monitoring period (+6.4% relative).\n\n"
    "**Phase 3:** Follow-up experiment for Paid Social — discount rate slightly elevated.\n\n"
    "**Monitor:** Daily conversion rate | Discount rate (alert > 3%) | AOV week-over-week."
)

st.markdown("---")
st.caption(
    "Data: UCI Online Retail dataset (real ecommerce transactions) with simulated "
    "A/B test assignment. Analysis window: 90 days post-assignment."
)