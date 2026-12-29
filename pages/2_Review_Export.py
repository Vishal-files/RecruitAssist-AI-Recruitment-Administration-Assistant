import streamlit as st
from app.ui import setup, choose_run, status_label, show_log
from app.tools.questions import question_bank
from app.tools.reports import pdf_report, json_report

wf = setup("Review & export", "Verify the extracted record and approve a role-only interview packet. Holding a draft is not an applicant decision.")
state = choose_run(wf,"review_select")
if not state:
    st.stop()
rid = state["id"]
st.write("Workflow status:",status_label(state["status"]))
if state["status"] in ("running","failed"):
    st.warning("This workflow needs completion before review.")
    st.stop()
for warning in state["warnings"]: st.warning(warning)
candidate = state["candidate"]
job = state["job"]
col1,col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.subheader("Extracted candidate record")
        st.caption("Unverified source excerpts, not assessments. Mentioned skills do not establish proficiency.")
        for key in ("name","email","phone"):
            st.caption(key.title())
            st.text(candidate.get(key) or "Not extracted")
        st.caption("Mentioned skills")
        st.text(", ".join(candidate.get("skills",[])) or "No catalog matches")
        for key in ("education","experience","projects"):
            st.caption(key.title())
            for val in candidate.get(key,[]): st.text(val)
            if not candidate.get(key): st.text("Not extracted")
with col2:
    with st.container(border=True):
        st.subheader("Role information")
        st.text(job.get("title",""))
        st.caption("Role topics")
        st.text(", ".join(job.get("skills",[])) or "General role")
        st.caption("Responsibility excerpts")
        for val in job.get("responsibilities",[]): st.text(val)
        if not job.get("responsibilities"): st.text("Not extracted")
        st.caption("Interview questions are independent of candidate information.")
st.subheader("Interview questions")
bank = question_bank(job["skills"])
if state["status"] == "awaiting_review":
    selected = st.multiselect("Choose 6–8 questions, with at least two general topics",list(bank),default=[q["id"] for q in state["questions"]],format_func=lambda i: bank[i]["question"],key=f"questions_{rid}")
    preview = [bank[i] for i in selected]
else:
    preview = state["questions"]
for i, q in enumerate(preview,1):
    with st.container(border=True):
        st.caption(f"{i:02d}  /  {q['topic']}")
        st.markdown(f"**{q['question']}**")
        st.caption("Follow-up: "+q["follow_up"])
if state["status"] in ("awaiting_review","held"):
    st.subheader("Human approval")
    reviewer = st.text_input("Reviewer name",max_chars=80,key=f"reviewer_{rid}")
    if state["status"]=="awaiting_review":
        confirmed = st.checkbox("I checked the extracted facts, reviewed the questions for relevance and fairness, and authorize local export.",key=f"confirmed_{rid}")
        a,b = st.columns(2)
        valid = 6 <= len(selected) <= 8 and sum(i.startswith("g:") for i in selected) >= 2
        if a.button("Approve interview packet", type="primary", disabled=not (confirmed and reviewer.strip() and valid)):
            try:
                wf.review(rid,"approve",reviewer,selected,confirmed); st.rerun()
            except ValueError as e: st.error(str(e))
        if b.button("Hold draft for correction",disabled=not reviewer.strip()):
            wf.review(rid,"hold",reviewer); st.rerun()
    elif st.button("Reopen draft review",disabled=not reviewer.strip()):
        wf.review(rid,"reopen",reviewer); st.rerun()
if state["status"]=="approved":
    st.success("Interview packet approved. Export is enabled.")
    st.text("Approved by "+state["review"]["reviewer"]+" · "+state["review"]["at"])
    a,b=st.columns(2)
    a.download_button("Download interview PDF",pdf_report(wf,rid),file_name=f"interview_{rid[:8]}.pdf",mime="application/pdf",type="primary")
    b.download_button("Download administrative JSON",json_report(wf,rid),file_name=f"record_{rid[:8]}.json",mime="application/json")
with st.expander("Audit trail"):
    show_log(state)
