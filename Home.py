import streamlit as st
from app.ui import setup, session_runs
from app.analytics import summarize

wf = setup("Recruitment workspace", "Prepare structured candidate records and role-based interview packets with human oversight.")
runs = session_runs(wf)
stats = summarize(runs)
st.markdown('<div class="hero"><h2>From resume to reviewed interview draft.</h2><p>Four specialized agents, transparent tool calls, local processing and a mandatory approval checkpoint.</p></div>', unsafe_allow_html=True)
st.caption("Current session · saved records remain available in Workflow History.")
a,b,c,d = st.columns(4)
a.metric("Workflows", stats["total"])
b.metric("Awaiting review", stats["status"].get("awaiting_review",0))
c.metric("Approved drafts", stats["status"].get("approved",0))
d.metric("Needs attention", stats["status"].get("failed",0)+stats["status"].get("running",0))
st.subheader("Agent workflow")
stages = [("Resume Parser","Reads PDF, DOCX or TXT and extracts an administrative record."),("Skills Extractor","Identifies explicitly mentioned skills from a controlled catalog."),("Job Analyst","Extracts role title, responsibilities and job topics."),("Interview Planner","Drafts from a curated question bank; optional local Ollama selects IDs."),("Human Review","Review and approve the draft before export.")]
for title, desc in stages:
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(desc)
st.caption("Administrative assistance only — no candidate scoring, ranking, rejection or hiring recommendations.")
