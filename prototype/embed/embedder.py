"""Embedder for the prototype. It calls the model that is part of macOS and stores each vector."""
from __future__ import annotations

import hashlib, json, subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


class LocalEmbedder:
    """Has the two methods that runic expects from an embedder."""

    def __init__(self, mode: str = "contextual", store: Path | None = None):
        self.mode, self.size = mode, 640 if mode == "sentence" else 512
        self.file = (store or HERE.parent / "runs" / "cache") / f"vectors-{mode}.npz"
        self.known: dict[str, np.ndarray] = {}
        if self.file.exists():
            data = np.load(self.file)
            self.known = dict(zip(data["keys"].tolist(), data["vectors"]))

    def matrix(self, texts: list[str]) -> np.ndarray:
        keys = [hashlib.sha256(t.encode()).hexdigest()[:24] for t in texts]
        new = {k: t for k, t in zip(keys, texts) if k not in self.known}
        if new:
            lines = "\n".join(json.dumps([t[:4000] or " "], ensure_ascii=False) for t in new.values())
            raw = subprocess.run([HERE / "embed", self.mode], input=lines.encode(), capture_output=True, check=True).stdout
            for k, v in zip(new, np.frombuffer(raw, dtype=np.float32).reshape(len(new), self.size)):
                self.known[k] = v / (np.linalg.norm(v) or 1)
            np.savez(self.file, keys=np.array(list(self.known)), vectors=np.array(list(self.known.values())))
        return np.array([self.known[k] for k in keys])

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return self.matrix(texts).tolist()

    def embed(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]
