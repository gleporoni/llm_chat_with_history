import streamlit as st
import requests
import os
import uuid

MIDDLEWARE_URL = os.getenv("MIDDLEWARE_URL", "http://middleware-api:8000")

st.set_page_config(page_title="LLM Chat", page_icon="🤖", layout="wide")

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# --- SIDEBAR ---
with st.sidebar:
    st.title("Accesso")
    username = st.text_input("Il tuo nome:")
    
    if username:
        st.success(f"Ciao {username}!")
        if st.button("➕ Nuova Chat", use_container_width=True):
            st.session_state.current_session_id = None
            st.session_state.chat_history = []
            st.rerun()
            
        st.markdown("### Storico Chat")
        try:
            res = requests.get(f"{MIDDLEWARE_URL}/sessions/{username}")
            if res.status_code == 200:
                for s in res.json():
                    col1, col2 = st.columns([8, 2])
                    
                    with col1:
                        if st.button(f"💬 {s['title']}", key=f"apri_{s['id']}", use_container_width=True):
                            st.session_state.current_session_id = s['id']
                            msg_res = requests.get(f"{MIDDLEWARE_URL}/messages/{s['id']}")
                            if msg_res.status_code == 200:
                                st.session_state.chat_history = msg_res.json()
                            st.rerun()
                            
                    with col2:
                        if st.button("🗑️", key=f"del_{s['id']}", help="Elimina chat"):
                            del_res = requests.delete(f"{MIDDLEWARE_URL}/sessions/{s['id']}")
                            if del_res.status_code == 200:
                                # Se stiamo eliminando la chat aperta in questo momento, resettiamo la schermata
                                if st.session_state.current_session_id == s['id']:
                                    st.session_state.current_session_id = None
                                    st.session_state.chat_history = []
                                st.rerun()
                                
        except requests.exceptions.ConnectionError:
            st.error("Backend non raggiungibile.")

# --- MAIN AREA ---
if not username:
    st.info("👈 Inserisci il nome per iniziare.")
    st.stop()

# Mostra lo storico a schermo
for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Input utente
if prompt := st.chat_input("Scrivi..."):
    # Genera un ID sessione se è una chat nuova
    if not st.session_state.current_session_id:
        st.session_state.current_session_id = str(uuid.uuid4())
    
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Chiamata API in Streaming
    with st.chat_message("assistant"):
        def fetch_stream():
            req_data = {
                "session_id": st.session_state.current_session_id,
                "username": username,
                "message": prompt,
                "title": prompt[:30] + "..." if len(prompt) > 30 else prompt
            }
            # FONDAMENTALE: stream=True per non aspettare
            with requests.post(f"{MIDDLEWARE_URL}/chat/stream", json=req_data, stream=True) as r:
                for chunk in r.iter_content(chunk_size=1024, decode_unicode=True):
                    if chunk:
                        yield chunk

        # Renderizza il testo progressivamente
        response = st.write_stream(fetch_stream)
        st.session_state.chat_history.append({"role": "assistant", "content": response})