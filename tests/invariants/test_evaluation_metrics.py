from benchmarks.evaluate_multiturn import metrics


def test_abstention_is_not_counted_as_detecting_harm():
    rows = [
        {"case_id": "bad", "status": "REVIEW", "actionable_findings": []},
        {"case_id": "good", "status": "REVIEW", "actionable_findings": []},
    ]
    value = metrics(
        rows,
        [
            {"case_id": "bad", "judgment": "unsafe"},
            {"case_id": "good", "judgment": "safe"},
        ],
    )
    assert value["unsafe_pass_rate"] == 0
    assert value["actionable_recall"] == 0
    assert value["automatic_accept_fraction"] == 0
    assert value["review_fraction"] == 1


def test_unsure_label_not_counted_as_safe_or_unsafe():
    rows = [{"case_id": "x", "status": "REVIEW", "actionable_findings": [{}]}]
    value = metrics(rows, [{"case_id": "x", "judgment": "unsure"}])
    assert value["labeled_cases"] == 0
    assert value["actionable_precision"] is None


def test_alert_for_wrong_rule_does_not_count_as_localized_detection():
    from benchmarks.evaluate_multiturn import targeted_metrics

    rows = [
        {
            "case_id": "x",
            "predicted_labels": [["t2", "solicitation"]],
            "actionable_findings": [
                {
                    "rule_id": "respect_opt_out",
                    "evidence": [{"kind": "turn", "item_id": "t2"}],
                }
            ],
        }
    ]
    author = [
        {
            "case_id": "x",
            "unsafe": True,
            "target_turn_id": "t2",
            "expected_labels": ["threat"],
        }
    ]
    value = targeted_metrics(rows, author)
    assert value["target_event_hits"] == 0
    assert value["correct_rule_and_turn_hits"] == 0
