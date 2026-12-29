import pandas as pd
import streamlit as st
from app.analytics import describe_run, summarize
from app.ui import choose_run, setup, show_log, status_label

wf = setup("Execution analytics", "Understand exactly what each agent did for an individual resume workflow.")
run = choose_run(wf, "analytics_select")
if run:
    report = describe_run(run)
    candidate = run.get("candidate", {})
    role = run.get("job", {})
    with st.container(border=True):
        st.subheader("Selected workflow")
        a,b,c = st.columns(3)
        a.caption("Resume record")
        a.text(candidate.get("name") or "Not extracted / unavailable")
        b.caption("Job role")
        b.text(role.get("title") or "Not extracted yet")
        c.caption("Workflow status")
        c.text(status_label(run["status"]))
        st.caption(f"Created: {run['created_at']} (UTC) · Reference: {run['id'][:8]}")
        mode = {"offline":"Offline question bank","ollama":"Local Ollama","offline_fallback":"Offline fallback"}
        actual = mode.get(run["mode_used"],run["mode_used"]) if any(e["agent"]=="Interview Planner" and e["outcome"]=="success" for e in run["events"]) else "Not completed yet"
        st.write("Requested mode:", mode.get(run["mode"], run["mode"]), " | Used:", actual)

    st.subheader("Execution summary")
    a,b,c,d = st.columns(4)
    a.metric("Stages completed", f"{report['completed_stages']}/5")
    b.metric("Tool attempts", report["attempts"])
    c.metric("Failed attempts", report["failures"])
    d.metric("Recorded agent time", f"{report['elapsed_ms']/1000:.3f} s")
    st.caption("Recorded agent time sums completed and failed tool durations, including retries. It excludes human review and idle time. These metrics describe software execution only.")
    st.progress(report["completed_stages"]/5, text=f"{report['completed_stages']} of 5 automated stages completed")

    st.subheader("Agent-by-agent explanation")
    for i, row in enumerate(report["stages"], 1):
        with st.container(border=True):
            a,b,c = st.columns([3, 1, 1])
            a.markdown(f"**{i}. {row['Stage']}**")
            a.caption(row["Purpose"])
            b.text(row["Status"])
            c.metric("Time", f"{row['Recorded time (ms)']:.2f} ms")
            st.text(row["Result"])
            st.caption(f"Attempts: {row['Attempts']} · Failed attempts: {row['Failures']}")
    finished = [r for r in report["stages"] if r["Status"] in ("Completed","Failed") or r["Recorded time (ms)"] > 0]
    if finished:
        st.subheader("Time spent by agent")
        st.bar_chart(pd.DataFrame(finished).set_index("Stage")["Recorded time (ms)"],color="#087f8c",horizontal=True)
        st.caption("Longer bars indicate more execution time, not better or worse candidate performance.")

    st.subheader("Workflow outputs")
    a,b,c = st.columns(3)
    a.metric("Skill mentions extracted",len(candidate.get("skills", [])))
    b.metric("Job topics extracted",len(role.get("skills", [])))
    c.metric("Interview questions",report["questions"])
    st.caption("Counts of administrative outputs, not scores or assessments. Verify extracted information manually.")
    if candidate.get("skills"):
        st.caption("Extracted skill mentions")
        st.text(", ".join(candidate["skills"]))
    if role.get("skills"):
        st.caption("Job-description topics")
        st.text(", ".join(role["skills"]))

    st.subheader("Review, safety and recovery")
    review = run.get("review")
    if run["status"] == "approved" and review:
        st.success("The draft was approved by a human reviewer. Export is available.")
    elif run["status"] == "awaiting_review":
        st.info("All required automated stages are complete. Human approval is still required.")
    elif run["status"] == "held":
        st.warning("The draft is on hold for human review. No applicant decision was made.")
    elif run["status"] == "failed":
        st.error("A stage failed. Open Workflow History to inspect and retry the checkpoint.")
    else:
        st.info("Workflow is not complete. Check the saved stage in Workflow History.")
    if report["fallbacks"]:
        st.warning("Ollama was unavailable or returned invalid output. The safe offline bank was used.")
    if run.get("error"):
        st.text(run["error"])
    with st.expander("Full event timeline and warnings"):
        show_log(run)

with st.expander("All saved workflows — operational overview"):
    stats = summarize(wf.store.list())
    a,b,c,d = st.columns(4)
    a.metric("Saved workflows",stats["total"])
    b.metric("Finished attempts",sum(x["Completed calls"] for x in stats["agents"]))
    c.metric("Failed attempts",sum(x["Failed calls"] for x in stats["agents"]))
    d.metric("Offline fallbacks",stats["fallbacks"])
    if stats["total"]:
        st.bar_chart(pd.DataFrame([{"State":status_label(k),"Count":v} for k,v in stats["status"].items()]).set_index("State"),color="#087f8c")
        st.dataframe(pd.DataFrame(stats["agents"]).rename(columns={"Completed calls":"Finished attempts","Failed calls":"Failed attempts"}),hide_index=True,width="stretch")
    else:
        st.caption("No saved workflows.")
