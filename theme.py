import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# emerald, gold, mahogany, deep green, sage, bronze
PALETTE = ["#1f7a5c", "#c9a227", "#6b2f1f", "#0f4d3a", "#7fb59a", "#a67c3d"]

CSS = """
<style>
h1, h2, h3 {font-family: Georgia, serif; color: #0f4d3a;}
h1 {border-bottom: 3px double #c9a227; padding-bottom: 6px;}
[data-testid="stMetric"] {background: #fffdf6; border: 1px solid #c9a227;
    border-left: 6px solid #1f7a5c; padding: 10px 14px; border-radius: 2px;}
[data-testid="stSidebar"] {border-right: 3px solid #c9a227;}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {color: #0f4d3a;}
</style>
"""


def apply():
    t = go.layout.Template()
    t.layout.colorway = PALETTE
    t.layout.font = dict(family="Georgia, serif", color="#1e2a24")
    t.layout.paper_bgcolor = "rgba(0,0,0,0)"
    t.layout.plot_bgcolor = "rgba(255,253,246,0.7)"
    t.layout.xaxis = dict(gridcolor="#d6d2bd")
    t.layout.yaxis = dict(gridcolor="#d6d2bd")
    pio.templates["gallery"] = t
    pio.templates.default = "gallery"
    px.defaults.color_continuous_scale = [[0, "#f6f1e4"], [1, "#0f4d3a"]]
    st.markdown(CSS, unsafe_allow_html=True)