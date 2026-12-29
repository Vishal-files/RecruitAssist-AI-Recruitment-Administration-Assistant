"""Shared dashboard layout and local workflow service."""
import streamlit as st
from .config import DB_PATH
from .workflow import Workflow

@st.cache_resource
def service(path):
    return Workflow(path)

def setup(title, subtitle):
    st.set_page_config(page_title=f"{title} | RecruitAssist AI", page_icon="◆", layout="wide")
    st.markdown("""
    <style>
    .block-container {max-width: 1180px; padding-top: 2.5rem; padding-bottom: 3rem;}
    [data-testid="stSidebar"] {background:#143148; color:#f7fbff;}
    [data-testid="stSidebar"] * {color:#e5edf5;}
    [data-testid="stSidebar"] a:hover {color:#85e3db;}
    [data-testid="stMetric"] {border:1px solid #dce6ed; padding:1rem; border-radius:14px; background:white;}
    div[data-testid="stMetricValue"] {font-weight:650; color:#143148;}
    [data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px;}
    h1,h2,h3 {letter-spacing:-0.03em;}
    .brand {font-size: .74rem; font-weight: 750; color:#087f8c; letter-spacing:.15em; margin-bottom:.55rem;}
    .hero {padding:1.4rem 1.6rem; border-radius:16px; color:white; background:linear-gradient(115deg,#143148,#116771); margin-bottom:1.1rem;}
    .hero h2 {color:#fff; margin:0; line-height:1.3;}
    .hero p {color:#e3f3f3; margin:.6rem 0 0;}
    .stCaption {color:#536581;}
    </style>
    """, unsafe_allow_html=True)
    wf = service(str(DB_PATH))
    st.sidebar.markdown("### RecruitAssist AI")
    recent = session_runs(wf)
    if recent:
        st.sidebar.divider()
        st.sidebar.markdown("**Recent activity**")
        for i, record in enumerate(recent[:5], 1):
            st.sidebar.caption(f"Recent workflow {i} · {status_label(record['status'])}")
    st.markdown('<div class="brand">RECRUITASSIST AI</div>', unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)
    return wf

def status_label(status):
    return {"running":"In progress", "failed":"Needs attention", "awaiting_review":"Awaiting review", "approved":"Approved draft", "held":"Draft on hold"}.get(status,status)

def session_runs(wf):
    """Only workflows started in the current browser session."""
    ids = set(st.session_state.get("session_run_ids", []))
    return [r for r in wf.store.list() if r["id"] in ids]

def register_run(run_id):
    ids = list(st.session_state.get("session_run_ids", []))
    if run_id not in ids:
        st.session_state["session_run_ids"] = ids + [run_id]
    st.session_state["active_run"] = run_id
    for key in ("review_select", "analytics_select", "history_select"):
        st.session_state.pop(key, None)

def choose_run(wf, key):
    runs = wf.store.list()
    if not runs:
        st.info("No workflows yet. Start one from New workflow.")
        return None
    index = next((i for i, r in enumerate(runs) if r["id"] == st.session_state.get("active_run")), None)
    mapping = {r["id"]:r for r in runs}
    rid = st.selectbox("Workflow", list(mapping), index=index, key=key, placeholder="Select a saved workflow", format_func=lambda rid: f"{mapping[rid].get('job', {}).get('title') or 'Resume workflow'} · {mapping[rid]['created_at'][:16].replace('T', ' ')} UTC · {rid[:8]}")
    if rid is None:
        st.info("Select a workflow to view its details, or start a new workflow.")
        return None
    return wf.store.get(rid)

def show_log(state):
    st.dataframe(state["events"], hide_index=True, width="stretch", column_config={"duration_ms":st.column_config.NumberColumn("Latency (ms)", format="%.2f"), "detail":"Output summary / decision"})
    if state["warnings"]:
        for warning in state["warnings"]: st.warning(warning)
