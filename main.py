import streamlit as st

pg = st.navigation(
    [
        st.Page("pages/1_Gallery (8).py", title="Gallery",
                url_path="gallery", default=True),
        st.Page("app.py", title="Dashboard", url_path="dashboard"),
        st.Page("pages/Upload_Data.py", title="Upload Data",
                url_path="upload"),
        st.Page("pages/3_Recommendations (6).py", title="Recommendations",
                url_path="recommendations"),
        st.Page("pages/Customer_Lookup.py", title="Customer Lookup",
                url_path="lookup"),
    ],
    position="hidden",
)
pg.run()