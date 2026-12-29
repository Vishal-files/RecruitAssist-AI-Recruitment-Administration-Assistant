"""Run a synthetic demonstration. Export only with explicit human approval."""
import argparse
from pathlib import Path
import tempfile
from app.config import ROOT
from app.workflow import Workflow
from app.tools.reports import pdf_report,json_report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--approve",action="store_true",help="Confirm you reviewed and approve the synthetic draft.")
    p.add_argument("--reviewer",default="")
    p.add_argument("--ollama",action="store_true")
    p.add_argument("--out",type=Path,default=ROOT/"exports")
    args=p.parse_args()
    if args.approve and not args.reviewer.strip():
        p.error("--approve requires --reviewer")
    with tempfile.TemporaryDirectory() as tmp:
        w=Workflow(Path(tmp)/"demo.sqlite3")
        s=w.start(resume_text=(ROOT/"examples/resume.txt").read_text(),jd=(ROOT/"examples/job.txt").read_text(),use_model=args.ollama)
        print("Status:",s["status"],"| Mode:",s["mode_used"])
        for q in s["questions"]: print("-",q["question"])
        if s["status"]!="awaiting_review":
            raise SystemExit(s["error"])
        if args.approve:
            w.review(s["id"],"approve",args.reviewer,confirmed=True)
            args.out.mkdir(parents=True,exist_ok=True)
            (args.out/"demo_interview.pdf").write_bytes(pdf_report(w,s["id"]))
            (args.out/"demo_record.json").write_bytes(json_report(w,s["id"]))
            print("Approved exports:",args.out)
        else:
            print("Export blocked pending human approval. Review questions, then use --approve --reviewer NAME.")
if __name__=="__main__": main()
