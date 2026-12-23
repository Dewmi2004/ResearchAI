import os
import sys
import tempfile
from pathlib import Path

# Must be set before the app is imported.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.research_engine.providers import PROVIDERS
from app.modules.research_engine.providers.base import RawPaper


class FakeProvider:
    def __init__(self, name, papers=None, fail=False):
        self.name, self.papers, self.fail = name, papers or [], fail

    def search(self, query, limit):
        if self.fail:
            raise RuntimeError("boom")
        return self.papers[:limit]


ARXIV = [
    RawPaper("arxiv", "2401.0001", "Graph neural networks for molecule property prediction",
             "We study graph neural networks for predicting molecule properties. "
             "Our approach improves accuracy on standard benchmarks significantly.",
             ["Ada Lovelace"], 2024, "http://arxiv.org/abs/2401.0001", None, "10.1/gnn"),
    RawPaper("arxiv", "2401.0002", "A survey of protein folding with transformers",
             "This survey reviews transformer models applied to protein folding problems.",
             ["Alan Turing"], 2023),
]
OPENALEX = [
    RawPaper("openalex", "W1", "Graph Neural Networks for Molecule Property Prediction",
             "Graph neural networks predict molecule properties with strong results across datasets.",
             ["Ada Lovelace"], 2024, doi="10.1/GNN", citation_count=42),  # duplicate of arxiv by DOI
    RawPaper("openalex", "W2", "Cooking pasta at altitude", "Boiling points change with altitude.",
             ["Chef X"], 2010, citation_count=3),
]


@pytest.fixture()
def client():
    saved = dict(PROVIDERS)
    PROVIDERS.clear()
    PROVIDERS.update({"arxiv": FakeProvider("arxiv", ARXIV),
                      "openalex": FakeProvider("openalex", OPENALEX),
                      "broken": FakeProvider("broken", fail=True)})
    with TestClient(app) as c:
        yield c
    PROVIDERS.clear()
    PROVIDERS.update(saved)
