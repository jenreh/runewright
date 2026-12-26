"""Code of the project. The generator writes this file once and never changes it again."""
from __future__ import annotations

import contentgraph as content


def adjust(pipeline: content.GraphPipeline) -> content.GraphPipeline:
    """Change or extend the pipeline here, e.g. another way to name the subject of a document."""
    return pipeline
