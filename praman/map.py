"""Places every passage in 3D so that passages about similar things sit together."""

import json
from pathlib import Path

import numpy as np

from .index import Index


def draw(index: Index, folder: Path) -> None:
    from umap import UMAP

    places = UMAP(n_components=3, metric="cosine", n_neighbors=20, min_dist=0.05, random_state=7)
    write(index, places.fit_transform(index.vectors), folder)


def write(index: Index, places: np.ndarray, folder: Path) -> None:
    """Whole numbers of 16 bits each: x, y and z for every passage, then the titles once each."""
    folder.mkdir(parents=True, exist_ok=True)
    # A few passages land far away. Clipping them lets the rest fill the space.
    low, high = np.percentile(places, [0.5, 99.5], axis=0)
    centred = (places - (low + high) / 2) / (high - low).max() * 2
    (np.clip(centred, -1, 1) * 32767).astype("<i2").tofile(folder / "map.bin")
    titles = list(dict.fromkeys(p.title for p in index.passages))
    number = {title: n for n, title in enumerate(titles)}
    content = {"titles": titles, "title_of": [number[p.title] for p in index.passages]}
    (folder / "map.json").write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
