import pytest

from invoice_agent.config import Limits, load_limits, missing_secrets
from invoice_agent.limits import BudgetExceeded, DailyBudget, HourlyRateLimiter, call_cost, check_attachment


def test_call_cost_uses_the_price_table():
    # 1M input + 100k output on Sonnet: $2 + $1
    assert call_cost("claude-sonnet-5-5", 1_000_000, 100_000) == pytest.approx(3.0)


def test_budget_stops_at_the_cap():  # spec §7 check 9
    budget = DailyBudget(cap_usd=0.01)
    budget.check()
    budget.record("claude-sonnet-5-5", 5_000, 500)  # $0.015
    with pytest.raises(BudgetExceeded):
        budget.check()


def test_budget_counts_tokens():
    budget = DailyBudget(cap_usd=1.0)
    budget.record("claude-haiku-5-5", 1_500, 80)
    budget.record("claude-haiku-5-5", 1_200, 60)
    assert (budget.input_tokens, budget.output_tokens) == (2_700, 140)


def test_attachment_over_10mb_is_rejected():  # spec §7 check 10
    limit = Limits().max_attachment_bytes
    assert check_attachment(limit, limit) is None
    assert "over the 10 MB limit" in check_attachment(limit + 1, limit)
    assert check_attachment(0, limit) == "empty attachment"


def test_21st_upload_in_the_hour_is_refused():
    limiter = HourlyRateLimiter(limit=20)
    assert all(limiter.allow("dana", now=float(i)) for i in range(20))
    assert not limiter.allow("dana", now=100.0)
    assert limiter.allow("bookkeeper", now=100.0)  # per user
    assert limiter.allow("dana", now=3600.0)  # the first hit left the window


def test_limits_and_secrets_come_from_env():
    assert load_limits({"DAILY_BUDGET_USD": "2.5"}).daily_budget_usd == 2.5
    assert load_limits({}).daily_budget_usd == 1.0
    assert "ANTHROPIC_API_KEY" in missing_secrets({"DATABASE_URL": "x"})
