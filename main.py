import streamlit as st

pg = st.navigation(
    [
        st.Page("pages/1_Gallery (8).py", title="Gallery", url_path="gallery", default=True),
        st.Page("app.py", title="Dashboard", url_path="dashboard"),
        st.Page("pages/Upload_Data.py", title="Upload Data", url_path="upload"),
    ],
    position="hidden",
)
pg.run()