"""Display the existing website in a bidirectional Streamlit iframe."""

import os
import json
from urllib import request as urlrequest
from urllib import error as urlerror
from urllib import parse as urlparse
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from forum_store import respond

ROOT = Path(__file__).resolve().parent
WIDGET_KEY = "beyond_the_game_website"
PAGES = {"home", "explore", "introduction", "emerging", "started", "forum", "about"}
site = declare_component("website", path=str(ROOT / "assets"))

st.set_page_config(page_title="Beyond the Game", page_icon="🏐", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown("""<style>
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {background:#f8f4e9!important;}
[data-testid="stHeader"], [data-testid="stToolbar"], footer {display:none!important;}
[data-testid="stMain"] {overflow:hidden!important;}
[data-testid="stMainBlockContainer"] {padding:0!important;max-width:none!important;}
[data-testid="stVerticalBlock"] {gap:0!important;}
iframe[title$=".website"] {display:block;border:0!important;height:100dvh!important;}
</style>""", unsafe_allow_html=True)


def contact_value(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except FileNotFoundError:
        return None


def send_contact(payload):
    request_id = payload.get("id")
    name = str(payload.get("name", "")).strip()[:80]
    message = str(payload.get("message", "")).strip()[:600]
    if not name or len(message) < 10:
        return {"id": request_id, "error": "請填寫稱呼及至少 10 字的建議。"}
    recipient = contact_value("BTG_CONTACT_EMAIL")
    if not recipient:
        return {"id": request_id, "error": "留言暫時未能送出，請稍後再試。"}
    body = urlparse.urlencode({"name": name, "message": message,
                               "_subject": "Beyond the Game 網站新留言"}).encode("utf-8")
    outgoing = urlrequest.Request(
        "https://formsubmit.co/ajax/" + recipient,
        data=body, headers={"Content-Type": "application/x-www-form-urlencoded",
                            "Accept": "application/json"},
        method="POST")
    try:
        with urlrequest.urlopen(outgoing, timeout=12) as response:
            result = json.load(response)
    except (urlerror.URLError, TimeoutError, ValueError):
        return {"id": request_id, "error": "留言未能送出，請稍後再試。"}
    if result.get("success") in (True, "true", "True"):
        return {"id": request_id, "sent": True}
    return {"id": request_id, "error": "留言未能送出，請稍後再試。"}


def handle_forum_request():
    payload = st.session_state[WIDGET_KEY]
    if payload.get("action") == "navigate":
        destination = payload.get("page")
        if destination in PAGES:
            st.query_params["page"] = destination
            if destination == "introduction" and payload.get("sport"):
                st.query_params["sport"] = str(payload["sport"])[:40]
            elif "sport" in st.query_params:
                del st.query_params["sport"]
        return
    if payload.get("action") == "contact":
        st.session_state["forum_response"] = send_contact(payload)
        return
    database_url = os.getenv("BTG_FORUM_DATABASE_URL")
    if not database_url:
        try:
            database_url = st.secrets.get("BTG_FORUM_DATABASE_URL")
        except FileNotFoundError:
            pass
    st.session_state["forum_response"] = respond(payload, database_url)


initial_page = st.query_params.get("page", "home")
if initial_page not in PAGES:
    initial_page = "home"
site(key=WIDGET_KEY, forum_response=st.session_state.get("forum_response"),
     initial_page=initial_page, initial_sport=st.query_params.get("sport", ""),
     on_change=handle_forum_request)
