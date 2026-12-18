"""Write a bounded, deterministic blueprint QA report."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
from reela.contact_sheet import qa_report

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--reel',type=Path,default=Path('reel.json')); ap.add_argument('--layout-report',type=Path,default=Path('output/layout-report.json')); ap.add_argument('--out',type=Path,default=Path('output/qa-report.json')); args=ap.parse_args()
    blueprint=json.loads(args.reel.read_text(encoding='utf-8')); layout=json.loads(args.layout_report.read_text(encoding='utf-8')) if args.layout_report.exists() else None
    report=qa_report(blueprint,layout); args.out.parent.mkdir(parents=True,exist_ok=True); args.out.write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2))

if __name__ == '__main__': main()
