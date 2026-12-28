# runewright-projects

Projects of Runewright: their members, the roles and the page with all of them.

| Folder | Content |
|---|---|
| `backend/` | Tables, queries, rules and the `ProjectService`. It works without Reflex. |
| `state/` | What the page holds while it is open. |
| `components/` | The parts of the page. |
| `pages.py` | `create_projects_page(frame)` adds the page. The app gives it the frame. |

Other packages call `require_role` before they read or change something in a project.
