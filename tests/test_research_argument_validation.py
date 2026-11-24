"""Rejected research arguments can be corrected within the original budget."""
import json

import pytest

from app.assistant_rest import validate_arguments
from app.llm_assistant import AssistantError, PortfolioAssistant, assistant_settings
from app.security_enrichment import WEB_CATALOG


@pytest.mark.parametrize("tool", ["read_security_source", "follow_security_source"])
@pytest.mark.parametrize("query", ["", "x" * 201])
def test_document_query_lengths_match_the_declared_tool_schema(tool, query):
    arguments = {"security_key": "COUNTRY:US", "source_id": "source-example", "query": query}
    if tool == "follow_security_source":
        arguments["link_id"] = "link-example"
    with pytest.raises(AssistantError, match="query argument.*1 and 200"):
        validate_arguments(arguments, WEB_CATALOG[tool]["parameters"])


@pytest.mark.parametrize("query", ["x", "x" * 200])
def test_document_query_boundaries_remain_available(query):
    arguments = {"security_key": "COUNTRY:US", "source_id": "source-example", "query": query}
    assert validate_arguments(arguments, WEB_CATALOG["read_security_source"]["parameters"]) == arguments


def test_planner_corrects_query_without_sending_invalid_rest_or_resetting_budget():
    catalog = {"read_security_source": WEB_CATALOG["read_security_source"]}
    arguments = {"security_key": "COUNTRY:US", "source_id": "source-example"}
    responses = iter([
        {"role": "assistant", "tool_calls": [{"id": "invalid", "function": {
            "name": "read_security_source", "arguments": json.dumps({**arguments, "query": "x" * 201})}}]},
        {"role": "assistant", "tool_calls": [{"id": "corrected", "function": {
            "name": "read_security_source", "arguments": json.dumps({**arguments, "query": "issuer ratings"})}}]},
        {"role": "assistant", "content": '{"records":[]}'},
    ])
    seen, requests = [], []
    def caller(**kwargs):
        seen.append(json.loads(json.dumps(kwargs["messages"])))
        return {"choices": [{"message": next(responses)}]}
    settings = assistant_settings({"llm": {"enabled": True, "provider": "openai",
        "base_url": "https://model.example", "api_key": "synthetic", "model": "synthetic"}})
    settings.update(max_tool_loops=3, max_rest_calls=6, research_mode=True)
    assistant = PortfolioAssistant(settings, catalog, caller=caller)
    result = assistant.ask("Read the supplied public source", "en",
        lambda name, args: requests.append((name, args)) or {"evidence": []}, cache_read_results=True)
    assert result["model_requests"] == 3 and result["rest_requests"] == 1
    assert [args["query"] for _, args in requests] == ["issuer ratings"]
    feedback = seen[1][-1]
    assert feedback["role"] == "tool" and "1 and 200" in feedback["content"]
