"""Aggregates the library module. Parts 32-39 plug in by adding files:
    models*.py  -> imported so their tables register with SQLAlchemy
    routes_*.py -> each exposes `router`, mounted automatically
    step_*.py   -> ingestion steps (see pipeline.py)
"""
import importlib
import pkgutil

from fastapi import APIRouter

import app.modules.library as _pkg


def _load(prefix: str) -> list:
    names = sorted(m.name for m in pkgutil.iter_modules(_pkg.__path__) if m.name.startswith(prefix))
    return [importlib.import_module(f"{_pkg.__name__}.{n}") for n in names]


_load("models")
router = APIRouter()
for _mod in _load("routes_"):
    router.include_router(_mod.router)
