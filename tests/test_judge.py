import json
from types import SimpleNamespace
from unittest.mock import patch, MagicMock

import pytest
from backend.services.evaluation_service import evaluation_service
from backend.routes import optimize


def evaluate(payload):
    with patch("backend.services.evaluation_service.get_provider") as provider:
        if isinstance(payload, Exception):
            provider.side_effect = payload
        else:
            provider.return_value.complete.return_value.content = payload
        return evaluation_service.evaluate("prompt", "output", "custom", 25, 100)


def valid(**changes):
    return json.dumps(dict(dict(relevance=8, clarity=7, structure=8, format_adherence=7,
                                completeness=7, hallucination_risk=1, explanation="ok"), **changes))


@pytest.mark.parametrize("payload", [TimeoutError(), "{", "[]", "{}", valid(clarity=True),
                                     valid(relevance=-1), valid(structure=11), valid(clarity=float("nan"))])
def test_invalid_judge(payload):
    assert evaluate(payload) is None


def test_zero_is_a_valid_score():
    assert evaluate(valid(clarity=0))["clarity"] == 0


@pytest.mark.parametrize("partial", [False, True])
def test_failed_variants_excluded(partial):
    request = optimize.OptimizeStartRequest(initial_prompt="Test", task_type="custom", num_variants=2)
    db = MagicMock()
    row = db.query.return_value.filter.return_value.first.return_value
    row.id, row.content, row.strategy = 1, "text", "baseline"
    row.output_text, row.latency_ms, row.total_tokens = "answer", 1, 2
    with patch.object(optimize, "generate_variants", return_value=SimpleNamespace(session_id=1, task_type="custom")), \
         patch.object(optimize.experiment_runner, "run_all_variants", return_value=[row, row]), \
         patch.object(optimize.evaluation_service, "evaluate", side_effect=[None, {"task_weighted_score": 7} if partial else None]), \
         patch.object(optimize.ranking_service, "rank_and_explain", return_value=dict(best_variant_id=1, ranking_json="[]", reasoning="ok")) as rank:
        if partial:
            response = optimize.full_cycle_optimization(request, db)
            assert len(rank.call_args.kwargs["evaluations"]) == len(response.results) == response.failed_count == 1
        else:
            with pytest.raises(optimize.HTTPException) as err:
                optimize.full_cycle_optimization(request, db)
            assert err.value.status_code == 502
            rank.assert_not_called()
