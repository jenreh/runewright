# runewright-runs

Runs of a project: a program drafts an ontology from the documents, or reads them with it.
The package has the worker, the process dock, the page Runs and the dialog "New analysis".

| Folder | Content |
|---|---|
| `configuration.py` | How much a run may cost, which computers are your own, and where the answers are kept. |
| `backend/` | Tables, the `RunService` for the pages, and the worker. It works without Reflex. |
| `state/` | What the pages hold while they are open. |
| `components/` | The parts of the page, the dialogs and the dock. |
| `pages.py` | `create_runs_page(frame)` adds the page. The app gives it the frame. |

These parts of `backend/` belong to the worker:

| File | Content |
|---|---|
| `program.py` | Keeps the program of the worker running next to the app. |
| `queue.py` | Takes a run from the table, reports about it and closes it. |
| `worker.py` | Carries out one run after the other, and hands a run back when it has to leave. |
| `jobs.py` | The two kinds of runs: look for types, and read the documents. |
| `control.py` | Counts the cost, and stops a run when a person or the limit asks for it. |

The package does not know the documents. The app gives it an object that follows the
protocol `Sources`, and starts the worker with it in `runewright_app/worker.py`.

A test never calls a model. `tests/support/runs.py` has a stand-in for it.
