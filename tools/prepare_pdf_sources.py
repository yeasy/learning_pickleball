#!/usr/bin/env python3
"""Stage each language with its shared images inside the mdPress book root."""

import argparse
import shutil
from pathlib import Path


def prepare(source: Path, destination: Path) -> None:
    for language in ("cn", "en"):
        edition = source / language
        staged = destination / language
        staged.mkdir(parents=True, exist_ok=False)
        for shared in ("_images", "sources"):
            shutil.copytree(source / shared, staged / shared)
        shutil.copyfile(edition / "book.json", staged / "book.json")
        if language == "en":
            shutil.copyfile(edition / "cover.png", staged / "cover.png")
        for chapter in edition.glob("*.md"):
            text = chapter.read_text(encoding="utf-8")
            for shared in ("_images", "sources"):
                text = text.replace(f"../{shared}/", f"{shared}/")
            (staged / chapter.name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(Path(__file__).resolve().parents[1], args.destination)
