from ddgs import DDGS
from ddgs.exceptions import DDGSException
from smolagents import Tool

UNAVAILABLE = (
    "Web search is unavailable right now (no search engine returned results). "
    "Do not search again: answer from your own knowledge and say so."
)


class KeylessWebSearchTool(Tool):
    """Web search with no API key that returns a message instead of raising."""

    name = "web_search"
    description = "Searches the web and returns the top results (title, link and snippet)."
    # smolagents reads tool metadata from class attributes, so a shared dict is intended
    inputs = {  # noqa: RUF012
        "query": {"type": "string", "description": "The search query to perform."}
    }
    output_type = "string"

    def __init__(self, max_results: int = 5, **kwargs):
        super().__init__(**kwargs)
        self.max_results = max_results

    def forward(self, query: str) -> str:
        try:
            # backend="auto" (the default) tries every free engine ddgs supports
            results = DDGS().text(query, max_results=self.max_results)
        except DDGSException:
            results = []
        if not results:
            # A message instead of an exception, so the agent stops retrying
            return UNAVAILABLE
        return "## Search Results\n\n" + "\n\n".join(
            f"[{r['title']}]({r['href']})\n{r['body']}" for r in results
        )
