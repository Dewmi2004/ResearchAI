# Part 36: Folders / collections

**Depends on:** parts 31-35. **Adds:** `models_folder.py`, `routes_folders.py`. No existing files modified.
Enables the `folder_id` filter in part 35's search automatically.

## Install
```bash
unzip researchai_module2_part36_folders.zip -d <folder that contains backend/>
```

## Behaviour
Nested folders (`parent_id`); a document can be in several folders. Sibling names are unique
case-insensitively. Moving a folder into itself or a descendant is rejected. Deleting a folder deletes its
subfolders and links but never the documents. Deleting a document removes its folder links.

## Endpoints (`/api/v1/library`)
| Method | Path | Notes |
|---|---|---|
| POST | `/folders` | `{name, parent_id?}` |
| GET | `/folders` | flat list with `document_count`; build the tree client-side |
| GET / PATCH / DELETE | `/folders/{id}` | PATCH renames and/or moves (`parent_id: null` = top level) |
| POST | `/folders/{id}/documents` | `{document_ids: [...]}`; reports `added` / `already_present` |
| DELETE | `/folders/{id}/documents/{document_id}` | |
| GET | `/folders/{id}/documents` | `include_subfolders`, `limit`, `offset` |
| POST | `/search` | now accepts `folder_id`, `include_subfolders` |

## Database
`migrations/005_library_folders.sql` creates `folders` and `folder_documents`.

## Test
```bash
cd backend && pytest tests/library/test_part36_folders.py -q
```
