#!/usr/bin/env python3
"""Render SVG figures to PNG so that DOCX readers without SVG support show them."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


SCALE = 2
CHROME_NAMES = ("google-chrome-stable", "google-chrome", "chromium-browser", "chromium", "chrome")
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class RenderError(RuntimeError):
    """A user-actionable rendering failure."""


def find_chrome() -> str:
    candidates = [os.environ.get("CHROME_BIN"), *map(shutil.which, CHROME_NAMES), MAC_CHROME]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise RenderError("Chrome is required to render SVG figures. Install it or set CHROME_BIN.")


def svg_size(text: str, name: str) -> tuple[int, int]:
    match = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', text)
    if not match:
        raise RenderError(f"{name} needs a viewBox that starts at 0 0")
    return round(float(match.group(1))), round(float(match.group(2)))


def render(sources: list[Path], targets: list[Path]) -> None:
    """Print every SVG on its own PDF page, then crop each page to a PNG."""
    if not sources:
        return
    if not shutil.which("pdftocairo"):
        raise RenderError("pdftocairo is required to render SVG figures. Install poppler-utils.")
    sizes = [svg_size(path.read_text(encoding="utf-8"), path.name) for path in sources]
    width = max(size[0] for size in sizes)
    height = max(size[1] for size in sizes)
    figures = "".join(
        f'<div><img src="{path.resolve().as_uri()}" width="{size[0]}" height="{size[1]}"></div>'
        for path, size in zip(sources, sizes)
    )
    page = (
        f"<!doctype html><meta charset=utf-8><style>@page{{size:{width}px {height}px;margin:0}}"
        "body{margin:0}img{display:block}"
        f"div{{height:{height}px;overflow:hidden;break-after:page}}div:last-child{{break-after:auto}}"
        f"</style>{figures}"
    )
    with tempfile.TemporaryDirectory(prefix="svg-to-png-") as tmp:
        temp = Path(tmp)
        (temp / "figures.html").write_text(page, encoding="utf-8")
        pdf = temp / "figures.pdf"
        command = [
            find_chrome(),
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--allow-file-access-from-files",
            f"--user-data-dir={temp / 'profile'}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf}",
            (temp / "figures.html").as_uri(),
        ]
        for attempt in range(3):
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
            except subprocess.TimeoutExpired:
                continue
            if result.returncode == 0 and pdf.is_file():
                break
        else:
            raise RenderError("Chrome did not produce the figure PDF after 3 attempts")
        for index, (target, size) in enumerate(zip(targets, sizes), start=1):
            target.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    "pdftocairo", "-png", "-singlefile", "-r", str(96 * SCALE),
                    "-f", str(index), "-l", str(index),
                    "-x", "0", "-y", "0", "-W", str(size[0] * SCALE), "-H", str(size[1] * SCALE),
                    str(pdf), str(target.with_suffix("")),
                ],
                check=True,
                capture_output=True,
            )
            if not target.is_file():
                raise RenderError(f"{sources[index - 1].name} was not rendered")
