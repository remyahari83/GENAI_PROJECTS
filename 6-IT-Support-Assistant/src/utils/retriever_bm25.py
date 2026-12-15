# utils/retriever_bm25.py
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document
import numpy as np
import re
import yaml
from pathlib import Path

# Config Loader
# ---------------------------
def load_config(config_path):
    project_root = Path(__file__).resolve().parents[2]

    config_path = Path(config_path)

    if not config_path.is_absolute():

        if config_path.parts[0] != "config":
            config_path = project_root / "config" / config_path
        else:
            config_path = project_root / config_path

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def simple_tokenize(text: str):
    """
    Basic tokenizer suitable for BM25. 
    You can enhance later (stopwords, lemmatization, etc.).
    """
    text = text.lower()
    tokens = re.findall(r"\b\w+\b", text)
    '''
    This line returns a list of all words in text, ignoring punctuation and splitting on whitespace or non-word characters. For example, "Hello, world!" → ["hello", "world"] (after lowercasing).
    '''
    return tokens


class BM25Retriever:
    def __init__(self, documents, config_path="config.yaml"):
        """
        documents: list[Document] — LangChain Document chunks
        """

        self.config = load_config(config_path)

        self.documents = documents
        self.corpus = [simple_tokenize(doc.page_content) for doc in documents]

        # Initialize BM25 with corpus
        self.bm25 = BM25Okapi(
            self.corpus,
            k1=self.config["bm25"]["k1"],
            b=self.config["bm25"]["b"],
        )

    def get_top_k(self, query: str, k=None):
        """
        Returns top-k matching Document objects based on BM25 lexical similarity.
        """
        if k is None:
            k = self.config["hybrid"]["k_sparse"]

        query_tokens = simple_tokenize(query)

        scores = self.bm25.get_scores(query_tokens)
        top_k_idx = np.argsort(scores)[::-1][:k]
        
        '''
        scores = np.array([0.2, 0.8, 0.5, 0.1])
        np.argsort(scores) → array([3, 0, 2, 1])
        np.argsort(scores)[::-1] → array([1, 2, 0, 3])
        np.argsort(scores)[::-1][:2] → array([1, 2])
        '''

        results = []
        for idx in top_k_idx:
            doc = self.documents[idx]
            results.append((doc, float(scores[idx])))

        return results
