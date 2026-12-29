import base64
import streamlit as st
from app.config import ROOT, MAX_FILE_BYTES
from app.ui import setup, status_label, show_log, register_run

wf = setup("New workflow", "Supply one resume and a job description. Start offline, or opt into local Ollama for question selection.")
def reset_form():
    for key in ("source", "resume_text", "resume_file", "jd", "planning_mode", "data_consent", "active_run", "last_new_run", "review_select", "analytics_select"):
        st.session_state.pop(key, None)

actions = st.columns([1, 1, 3])
if actions[0].button("Load synthetic demo", icon=":material/science:"):
    st.session_state["source"] = "Paste text"
    st.session_state["resume_text"] = (ROOT/"examples"/"resume.txt").read_text()
    st.session_state["jd"] = (ROOT/"examples"/"job.txt").read_text()
actions[1].button("Clear / new workflow", on_click=reset_form)
left,right = st.columns(2)
with left:
    st.subheader("Candidate resume")
    source = st.radio("Input method",["Paste text","Upload document"],horizontal=True,key="source")
    text, uploaded = "", None
    if source == "Paste text":
        text = st.text_area("Resume text",height=280,key="resume_text",max_chars=80000,placeholder="Paste a resume or load the demo...")
    else:
        uploaded = st.file_uploader("Resume file · PDF, DOCX or TXT · 5 MB",type=["pdf","docx","txt"],key="resume_file")
        st.caption("Scanned image PDFs require text extraction/OCR before upload.")
with right:
    st.subheader("Job description")
    jd = st.text_area("Job description",height=280,key="jd",max_chars=20000,placeholder="Role title, technical requirements and responsibilities...")
with st.container(border=True):
    st.subheader("Intelligence mode")
    mode = st.radio("Question planning",["Offline question bank (no model needed)","Local Ollama (optional)"],horizontal=True, label_visibility="collapsed",key="planning_mode")
    st.caption("Ollama receives only allowlisted job-topic question options, never resume text, personal data or raw job instructions. Model failure falls back to the validated offline bank.")
    consent = st.checkbox("I understand this prototype stores extracted records locally. I am authorized to process this document.",key="data_consent")
    if st.button("Run agent workflow",type="primary",disabled=not consent or not jd.strip() or not (text.strip() or uploaded)):
        try:
            if uploaded and uploaded.size > MAX_FILE_BYTES:
                raise ValueError("File exceeds 5 MB.")
            with st.spinner("Executing LangGraph agents and saving checkpoints…"):
                state = wf.start(resume_text=text, filename=uploaded.name if uploaded else "", encoded=base64.b64encode(uploaded.getvalue()).decode() if uploaded else "", jd=jd, use_model=mode.startswith("Local"))
            register_run(state["id"])
            st.session_state["last_new_run"] = state["id"]
            st.rerun()
        except Exception as e:
            st.error(str(e) if isinstance(e, ValueError) else "Unable to start the workflow. Check local setup.")
if st.session_state.get("last_new_run"):
    try:
        state = wf.store.get(st.session_state["last_new_run"])
        st.subheader("Latest run")
        st.write("Status:",status_label(state["status"]))
        if state["status"]=="awaiting_review":
            st.success("Agent draft ready. Human approval required.")
            st.page_link("pages/2_Review_Export.py",label="Open review",icon="📝")
            st.page_link("pages/4_Analytics.py",label="View this workflow’s analytics",icon="📊")
        elif state["status"]=="failed":
            st.error(state["error"])
            st.page_link("pages/3_History.py",label="Open history / retry")
        with st.expander("Execution trace"):
            show_log(state)
    except KeyError:
        st.session_state.pop("last_new_run",None)

else:
    st.caption("Workflow status: Ready for a new workflow.")
