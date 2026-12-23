from app.modules.research_engine.providers.arxiv import ArxivProvider
from app.modules.research_engine.providers.openalex import OpenAlexProvider

# Registry: add a new source by registering an object with .name and .search()
PROVIDERS = {p.name: p for p in (ArxivProvider(), OpenAlexProvider())}
