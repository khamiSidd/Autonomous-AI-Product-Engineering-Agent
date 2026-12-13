import json

from backend.app.evaluation.runner import run_evaluation_suite


def test_all_five_assignment_scenarios_pass_and_metrics_are_reported():
    report = run_evaluation_suite()
    print(json.dumps(report, indent=2, ensure_ascii=False))

    assert report["all_passed"] is True, report
    assert report["metrics"]["scenarios_passed"] == 5
    assert report["metrics"]["scenarios_total"] == 5
    assert report["metrics"]["classification_accuracy"] == 1.0
    assert report["metrics"]["requirement_completeness"] == 1.0
    assert report["metrics"]["tool_success_rate"] == 1.0
    assert report["metrics"]["recovery_success_rate"] == 1.0

    scenario_ids = {scenario["scenario_id"] for scenario in report["scenarios"]}
    assert scenario_ids == {
        "ambiguous_bug",
        "ambiguous_requirement",
        "incorrect_initial_classification",
        "conflicting_knowledge",
        "failed_autonomous_fix_recovery",
    }
