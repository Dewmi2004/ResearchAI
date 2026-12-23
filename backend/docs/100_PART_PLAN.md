# ResearchAI: 100-Part Build Plan

No ResearchAI master context was available in the workspace, so this plan assumes a default stack
(Python 3.11+, FastAPI, SQLAlchemy 2, SQLite by default / PostgreSQL optional, all free and open source).
Replace sections with your real master context when you share it.

Legend: **[M1]** = built in this delivery (Module 1: Intelligent Research Engine).

## Phase A: Foundation (1-10)
1. [M1] Repo layout and `backend/` package skeleton
2. [M1] Config via environment variables
3. [M1] Database engine, session, Base
4. [M1] FastAPI app factory, CORS, health endpoint
5. [M1] Module router registration pattern (`modules/<name>/router.py`)
6. [M1] SQL migration convention (`migrations/NNN_*.sql`)
7. [M1] Test harness (pytest, temp DB, TestClient)
8. Structured logging and request IDs
9. Auth (JWT, users, roles)
10. Docker Compose (api + postgres)

## Phase B: Module 1, Intelligent Research Engine (11-30)
11. [M1] Data model: `research_queries`
12. [M1] Data model: `papers`
13. [M1] Data model: `query_results`
14. [M1] Pydantic request/response schemas
15. [M1] Provider interface (`SearchProvider`)
16. [M1] arXiv provider (Atom XML parser)
17. [M1] OpenAlex provider (JSON, abstract reconstruction)
18. [M1] Provider registry and per-provider fault isolation
19. [M1] De-duplication (DOI, normalized title)
20. [M1] Embedding interface + hashing embedder (zero-dependency)
21. [M1] Optional sentence-transformers embedder
22. [M1] Hybrid ranking (semantic + keyword + citations + recency)
23. [M1] Extractive summarizer and theme extraction
24. [M1] BibTeX / JSON export
25. [M1] Service orchestration (`run_query`)
26. [M1] Background execution of searches
27. [M1] REST endpoints (create, list, get, results, summary, export)
28. [M1] Paper endpoints (get, bookmark)
29. [M1] Unit and API tests with mocked providers
30. [M1] README and usage docs

## Phase C: Module 2, Document Library and Ingestion (31-40)
31. PDF upload endpoint
32. PDF text extraction (pypdf / pdfminer)
33. Chunking strategy
34. Chunk embeddings table
35. Full-text semantic search over library
36. Folders / collections
37. Tags
38. Deduplication of uploads
39. Metadata enrichment via Crossref
40. Library tests

## Phase D: Module 3, Literature Review Generator (41-50)
41. Review outline generator
42. Section drafting from retrieved papers
43. Citation insertion and numbering
44. Reference list builder (APA/IEEE)
45. Local LLM adapter (Ollama)
46. Prompt templates
47. Hallucination guard (claim-to-source check)
48. Export to DOCX / Markdown
49. Review versioning
50. Review tests

## Phase E: Module 4, Citation and Knowledge Graph (51-60)
51. Citation edge model
52. OpenAlex reference ingestion
53. Graph build service
54. Centrality / influence metrics
55. Related-paper recommendations
56. Cluster detection (topic grouping)
57. Graph API (nodes/edges JSON)
58. Graph visualization endpoint data
59. Incremental graph updates
60. Graph tests

## Phase F: Module 5, Writing Assistant (61-70)
61. Document model and editor API
62. Grammar and style suggestions (LanguageTool)
63. Paraphrase assistance
64. Citation suggestions in context
65. Abstract generator
66. Section templates (IMRaD)
67. Plagiarism-risk heuristic (n-gram overlap)
68. Autosave and history
69. Export pipeline
70. Writing tests

## Phase G: Module 6, Data and Analysis Helper (71-80)
71. Dataset upload
72. Schema inference
73. Descriptive stats
74. Chart spec generation
75. Statistical test suggestions
76. Reproducible notebook export
77. Table extraction from PDFs
78. Methodology checker
79. Result narrative generator
80. Analysis tests

## Phase H: Module 7, Collaboration and Projects (81-90)
81. Projects and membership
82. Sharing and permissions
83. Comments and annotations
84. Activity feed
85. Notifications
86. Reading lists
87. Project-level search
88. Audit log
89. Rate limiting
90. Collaboration tests

## Phase I: Frontend and Release (91-100)
91. React + Vite scaffold
92. Search page (Module 1 UI)
93. Results and paper detail views
94. Library UI
95. Review editor UI
96. Graph visualization UI
97. End-to-end tests (Playwright)
98. CI pipeline (GitHub Actions)
99. Performance and caching (Redis optional)
100. Deployment guide and v1.0 release checklist
