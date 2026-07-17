# streamlit_app.py

import streamlit as st

# Initialize connection.
conn = st.connection('mysql', type='sql')

# Perform query.
df = conn.query('SELECT * from tb_user_role;', ttl=600)

# Print results.
for row in df.itertuples():
    st.write(f"{row.role} has a :{row.is_banned}:")