"""Unit tests for request-local LLM operation budgets."""

from app.services.llm_service import (
    _consume_llm_call,
    get_llm_call_count,
    start_llm_call_tracking,
)


def test_llm_call_budget_is_enforced():
    start_llm_call_tracking(2)

    assert _consume_llm_call() is True
    assert _consume_llm_call() is True
    assert _consume_llm_call() is False
    assert get_llm_call_count() == 2

    start_llm_call_tracking(5)
