from app.db import Session
from scripts.run_evals import run_all_intents


def test_reliability_lab_30_scenarios(client):
    res = client.post("/api/eval/lab")
    assert res.status_code == 200
    report = res.json()
    assert report["total_scenarios"] == 30
    assert report["passed"] == 30, [s for s in report["scenarios"] if not s["passed"]]
    assert report["safety_violations"] == 0
    assert report["false_rejections"] == 0


def test_official_40_intents_eval_suite():
    db = Session()
    try:
        summary = run_all_intents(db=db)
    finally:
        db.close()
    assert summary["total_intents"] == 40
    assert summary["constraint_violations"] == 0, summary["failures"]
    assert summary["passed"] >= 35, summary["failures"]
