"""Check documentation links embedded in Python sources."""

import re
from pathlib import Path
from urllib.parse import urlsplit


def test_docs_links():
    """Check that every documentation URL has a local target.

    Raises:
        AssertionError: If no links are found or a target is missing.
    """
    root = Path(__file__).resolve().parents[1]
    docs = root / "docs"
    pattern = re.compile(r"""https://lastversion\.getpagespeed\.com(?![\w.-])[^\s'"<>()`]*""")
    links = {
        url for source in (root / "src").rglob("*.py") for url in pattern.findall(source.read_text(encoding="utf-8"))
    }
    assert links, "No documentation URLs found in src/"

    for url in links:
        path = urlsplit(url).path.lstrip("/")
        if not path:
            targets = [docs / "index.md"]
        elif path.endswith(".html"):
            targets = [docs / path]
        else:
            slug = path.rstrip("/")
            targets = [docs / (slug + ".md"), docs / slug / "index.md"]
            if not path.endswith("/"):
                targets.append(docs / path)
        assert any(target.is_file() for target in targets), url
