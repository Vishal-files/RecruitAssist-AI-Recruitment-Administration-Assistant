import streamlit as st
from app.ui import setup, choose_run, status_label, show_log

wf = setup("Workflow history", "Inspect saved checkpoints, resume interrupted work, or remove local records.")
runs=wf.store.list()
if runs:
    st.dataframe([{"ID":r["id"][:8],"Created (UTC)":r["created_at"],"Status":status_label(r["status"]),"Last checkpoint":r["stage"],"Mode":r["mode_used"]} for r in runs],hide_index=True,width="stretch")
state=choose_run(wf,"history_select")
if not state: st.stop()
rid=state["id"]
st.subheader("Selected checkpoint")
st.text(rid)
a,b,c=st.columns(3)
a.metric("Status",status_label(state["status"]))
b.metric("Tool events",len(state["events"]))
c.metric("Stage",state["stage"])
if state["error"]: st.error(state["error"])
if state["status"] in ("running","failed"):
    st.caption("Retry resumes the failed or interrupted stage. If the input is invalid, start a new workflow with corrected data.")
    if st.button("Resume from checkpoint",type="primary"):
        with st.spinner("Recovering workflow…"):
            wf.resume(rid)
        st.session_state["active_run"]=rid
        st.rerun()
elif st.button("Open selected review"):
    st.session_state["active_run"]=rid
    st.session_state.pop("review_select",None)
    st.switch_page("pages/2_Review_Export.py")
show_log(state)
with st.expander("Delete this local record"):
    st.warning("Removes the saved record and its audit events. Exported files and backups are not removed.")
    confirmed=st.checkbox("Permanently remove this saved workflow",key=f"delete_{rid}")
    if st.button("Delete workflow",disabled=not confirmed):
        wf.delete(rid); st.session_state.pop("history_select",None); st.rerun()
