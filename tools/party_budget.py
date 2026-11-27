import re
from pathlib import Path

from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from smolagents import Tool

DATA_DIR = Path(__file__).parent.parent / "data" / "party_budget"


def _load_documents() -> list[Document]:
    """One Document per text file, with the file name as its source.

    Each file holds one rule with distinct wording, so BM25 can tell them apart.
    """
    return [
        Document(
            page_content=path.read_text(encoding="utf-8").strip(),
            metadata={"source": path.name},
        )
        for path in sorted(DATA_DIR.glob("*.txt"))
    ]


def _tokenize(text: str) -> list[str]:
    """Lowercase words without punctuation, so 'Guests,' matches 'guests'."""
    return re.findall(r"\w+", text.lower())


def _split(docs: list[Document]) -> list[Document]:
    """Split documents into smaller chunks for more precise search."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        add_start_index=True,
        strip_whitespace=True,
        separators=["\n\n", "\n", ".", " ", ""],
    )
    return text_splitter.split_documents(docs)


class PartyBudgetRetrieverTool(Tool):
    """Keyword search (BM25) over the party budgeting knowledge base."""

    name = "party_budget_retriever"
    description = (
        "Searches a party budgeting knowledge base. It explains how to calculate the "
        "maximum plate price, the maximum number of guests, or the total budget "
        "needed, and gives tips to reduce costs. Use the retrieved rule to do the "
        "calculation yourself."
    )
    # smolagents reads tool metadata from class attributes, so a shared dict is intended
    inputs = {  # noqa: RUF012
        "query": {
            "type": "string",
            "description": "What to look up, e.g. 'maximum number of guests budget plate price'.",
        }
    }
    output_type = "string"

    # No required arguments: smolagents requires __init__ params to have defaults
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Built once when the tool is created, then reused on every call
        self.retriever = BM25Retriever.from_documents(
            _split(_load_documents()), k=2, preprocess_func=_tokenize
        )

    def forward(self, query: str) -> str:
        docs = self.retriever.invoke(query)
        return "\nRetrieved advice:\n" + "".join(
            f"\n===== From {doc.metadata['source']} =====\n{doc.page_content}\n"
            for doc in docs
        )
