import pytest

from dependencies import buildLookupTools

# searchPolicies with the real funnel (OpenAI embeddings), only runs with: pytest -m rag
pytestmark = pytest.mark.rag


def testSearchPoliciesWithTheRealFunnel(funnel, question):
    tools = buildLookupTools(None, policyFunnel=funnel)

    output = tools.callTool("searchPolicies", {"question": question})

    assert 1 <= len(output.chunks) <= 5
    assert [chunk.number for chunk in output.chunks] == list(range(1, len(output.chunks) + 1))
    assert "BUL-2026-01" in [chunk.sourceId for chunk in output.chunks]
