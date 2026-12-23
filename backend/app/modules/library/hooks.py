"""Delete hooks: later parts register cleanup for data that hangs off a document.

derived=True  -> regenerable data (chunks, embeddings); also cleared on reprocess.
derived=False -> user data (folder links, tags); cleared only when the document is deleted.
Lower priority runs first, so dependants (embeddings) are removed before parents (chunks).
"""
from collections.abc import Callable

_HOOKS: list[tuple[int, bool, Callable]] = []


def register_delete_hook(priority: int, fn: Callable, derived: bool = False) -> None:
    if any(f is fn for _, _, f in _HOOKS):
        return
    _HOOKS.append((priority, derived, fn))
    _HOOKS.sort(key=lambda t: t[0])


def run_delete_hooks(db, document_id: int, derived_only: bool = False) -> None:
    for _, derived, fn in list(_HOOKS):
        if derived_only and not derived:
            continue
        fn(db, document_id)
