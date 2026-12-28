# runewright-documents

Documents of a project: upload, reading, the list and the preview.

| Folder | Content |
|---|---|
| `configuration.py` | Where the files are kept, and how large and how many they may be. |
| `backend/` | Tables, files, the check of the type, reading and the `DocumentService`. It works without Reflex. |
| `state/` | What the page holds while it is open. |
| `components/` | The parts of the page. |
| `api.py` | The REST route that returns a file to the members of its project. |
| `pages.py` | `create_documents_page(frame)` adds the page. The app gives it the frame. |

A file is read by `backend/reading_program.py` in a process of its own. This process
gets no settings and no passwords, because a file can be made to attack its reader.
