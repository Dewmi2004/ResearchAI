# Part 37: Tags

**Depends on:** parts 31-35 (part 36 not required). **Adds:** `models_tag.py`, `routes_tags.py`. No existing files modified.
Enables the `tag` filter in part 35's search automatically.

## Install
```bash
unzip researchai_module2_part37_tags.zip -d <folder that contains backend/>
```

## Behaviour
Tags are normalised (trim, lower-case, collapse spaces; 1-50 chars of letters, digits, space and `_ . - / +`).
Adding is idempotent and all-or-nothing (one invalid tag rejects the request). Tag listings only show tags in
use. Deleting a document removes its tag links.

## Endpoints (`/api/v1/library`)
| Method | Path | Notes |
|---|---|---|
| GET | `/tags` | `[{name, count}]`, most used first |
| GET | `/documents/{id}/tags` | |
| POST | `/documents/{id}/tags` | `{tags: [...]}` (max 20); returns full tag list |
| DELETE | `/documents/{id}/tags/{name}` | 404 if not attached |
| GET | `/tags/{name}/documents` | `limit`, `offset` |
| POST | `/search` | now accepts `tag` |

## Database
`migrations/006_library_tags.sql` creates `tags` and `document_tags`.

## Test
```bash
cd backend && pytest tests/library/test_part37_tags.py -q
```
