import json

import numpy as np

from praman.index import Index
from praman.library import MAX_DOCUMENTS, WORDS, Library, split
from praman.map import write

from .fakes import PASSAGES, FakeEmbedder


def test_passages_end_at_sentences_in_english_and_hindi():
    text = (
        "One two three. " * 60
        + "\n\n"
        + "\u092f\u0939 \u090f\u0915 \u0935\u093e\u0915\u094d\u092f \u0939\u0948\u0964 " * 60
    )
    passages = split(text, "t")
    assert len(passages) > 2
    assert all(p.text[-1] in ".\u0964" for p in passages)
    assert all(len(p.text.split()) <= WORDS for p in passages)


def test_old_documents_make_room_for_new_ones():
    library = Library(FakeEmbedder())
    keys = [library.add("a", f"metro {n}".encode())[0] for n in range(MAX_DOCUMENTS)]
    library.get(keys[0])
    library.add("b", b"chai")
    assert library.get(keys[0]) and not library.get(keys[1])


def test_the_map_has_a_place_and_a_title_for_every_passage(tmp_path):
    index = Index.build(PASSAGES, FakeEmbedder())
    write(index, np.arange(9.0).reshape(3, 3), tmp_path)
    places = np.fromfile(tmp_path / "map.bin", "<i2").reshape(-1, 3)
    content = json.loads((tmp_path / "map.json").read_text())
    assert places.shape == (3, 3) and abs(places).max() == 32767
    assert [content["titles"][n] for n in content["title_of"]] == [p.title for p in PASSAGES]
