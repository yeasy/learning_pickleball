import re
import tempfile
import unittest
from pathlib import Path

from tools.prepare_pdf_sources import prepare


class EditionImageTests(unittest.TestCase):
    def test_all_shared_images_are_inside_each_staged_book(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            staged = Path(directory)
            prepare(source, staged)
            for language in ("cn", "en"):
                cover = "_images/cover-cn.png" if language == "cn" else "cover.png"
                readme = (staged / language / "README.md").read_text(encoding="utf-8")
                self.assertIn(f'src="{cover}"', readme)
                self.assertTrue((staged / language / cover).is_file(), cover)
                image_count = 0
                for original in (source / language).glob("*.md"):
                    references = re.findall(
                        r"""\.\./(_images/[^)"'\s]+)""", original.read_text(encoding="utf-8")
                    )
                    chapter = staged / language / original.name
                    text = chapter.read_text(encoding="utf-8")
                    for image in references:
                        image_count += 1
                        self.assertNotIn(f"../{image}", text)
                        self.assertIn(image, text)
                        self.assertTrue((chapter.parent / image).is_file(), image)
                self.assertGreater(image_count, 0)
