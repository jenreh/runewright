# runewright-models

The models that a run can use: their services, keys and prices, and the page on which
an administrator sets them.

| Folder | Content |
|---|---|
| `backend/` | The table, the rules for a model and the `ModelService`. It works without Reflex, because the worker uses it too. |
| `state/` | What the page holds while it is open. Every event checks that the person is an administrator. |
| `components/` | The parts of the page. |
| `pages.py` | `create_models_page(frame)` adds the page. The app gives it the frame. |

The adapters for the services are in the core, in `runewright.models.providers`.

The table is empty after the installation. The key of a service is stored encrypted, and
the page never gets it back. It only shows whether there is one.
