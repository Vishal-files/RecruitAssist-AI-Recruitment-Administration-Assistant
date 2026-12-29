from pathlib import Path
from streamlit.testing.v1 import AppTest
import app.ui as ui
from app.workflow import Workflow

ROOT=Path(__file__).resolve().parent.parent

def test_multipage_demo_and_approval(tmp_path,monkeypatch):
    monkeypatch.setattr(ui,"DB_PATH",tmp_path/"ui.sqlite3")
    ui.service.clear()
    at=AppTest.from_file(str(ROOT/"Home.py"),default_timeout=20).run()
    assert not at.exception
    at.switch_page("pages/1_New_Workflow.py").run()
    assert not at.exception
    next(b for b in at.button if b.label=="Load synthetic demo").click().run()
    assert "Asha Demo" in at.text_area[0].value
    assert next(b for b in at.button if b.label=="Run agent workflow").disabled
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label=="Run agent workflow").click().run()
    assert not at.exception
    assert any("Human approval" in item.value for item in at.success)
    at.switch_page("pages/2_Review_Export.py").run()
    assert not at.exception
    assert len(at.get("download_button"))==0
    at.text_input[0].input("Test reviewer").run()
    at.checkbox[0].check().run()
    at.button[0].click().run()
    assert not at.exception
    assert len(at.get("download_button"))==2
    at.switch_page("pages/3_History.py").run()
    assert not at.exception
    at.switch_page("pages/4_Analytics.py").run()
    assert not at.exception
    assert Workflow(tmp_path/"ui.sqlite3").store.list()[0]["status"]=="approved"
    ui.service.clear()

def test_new_session_is_blank_with_saved_history(tmp_path,monkeypatch):
    monkeypatch.setattr(ui,"DB_PATH",tmp_path/"fresh.sqlite3")
    ui.service.clear()
    wf=Workflow(tmp_path/"fresh.sqlite3")
    saved=wf.start(resume_text="Name: Demo Person\nSkills\nPython",jd="Role: Developer\nRequirements: Python")
    at=AppTest.from_file(str(ROOT/"Home.py"),default_timeout=20).run()
    assert not at.exception
    assert [m.value for m in at.metric]==["0","0","0","0"]
    assert all(x.value not in ("Quick actions","Recent activity") for x in at.subheader)
    assert not any("AG-04" in m.value for m in at.sidebar.caption)
    at.switch_page("pages/1_New_Workflow.py").run()
    assert not at.exception
    assert all(not x.value for x in at.text_area)
    assert next(b for b in at.button if b.label=="Run agent workflow").disabled
    at.switch_page("pages/2_Review_Export.py").run()
    assert at.selectbox[0].value is None
    at.switch_page("pages/4_Analytics.py").run()
    assert at.selectbox[0].value is None
    at.selectbox[0].select(saved["id"]).run()
    assert not at.exception
    assert any(m.label=="Stages completed" and m.value=="5/5" for m in at.metric)
    at.switch_page("pages/3_History.py").run()
    assert not at.exception and len(wf.store.list())==1
    ui.service.clear()

def test_clear_form_preserves_saved_workflows(tmp_path,monkeypatch):
    monkeypatch.setattr(ui,"DB_PATH",tmp_path/"clear.sqlite3")
    ui.service.clear()
    at=AppTest.from_file(str(ROOT/"Home.py"),default_timeout=20).run()
    at.switch_page("pages/1_New_Workflow.py").run()
    next(b for b in at.button if b.label=="Load synthetic demo").click().run()
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label=="Run agent workflow").click().run()
    next(b for b in at.button if b.label=="Clear / new workflow").click().run()
    assert not at.exception
    assert all(not x.value for x in at.text_area)
    assert not at.checkbox[0].value
    assert len(Workflow(tmp_path/"clear.sqlite3").store.list())==1
    ui.service.clear()
