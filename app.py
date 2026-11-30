from scripts.imports import *

pg = st.navigation([
    st.Page("pages/welcome.py", title="Welcome !"),
    st.Page("pages/datavisualisation.py", title="Statistics"),
    st.Page("pages/predictions.py", title="Predictions")
])

pg.run()


