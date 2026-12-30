import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from vybe.storage import Library
class LibraryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = Library(Path(self.tmp.name))
        self.lib.init()
    def tearDown(self) -> None:
        self.tmp.cleanup()
    def test_examples_once(self) -> None:
        first = len(self.lib.list_works())
        self.assertGreaterEqual(first, 10)
        self.lib.init()
        self.assertEqual(len(self.lib.list_works()), first)
        self.assertEqual(len(self.lib.list_shelves()), 4)
    def test_search_mood_and_shelf_split(self) -> None:
        rainy = self.lib.list_works("pioggia")
        self.assertTrue(any(work["title"] == "Kid A" for work in rainy))
        loose = self.lib.list_works()
        shelved = self.lib.list_works(shelf_id=self.lib.list_shelves()[0]["id"])
        self.assertGreater(len(loose), len(shelved))
    def test_create_link_delete_cover(self) -> None:
        shelf_id = self.lib.create_shelf("In treno", "tra una fermata e l'altra", "ambient")
        work_id = self.lib.create_work(
            kind="canzone",
            title="Finestrino",
            artist="Qualcuno",
            genre="ambient",
            mood="viaggio",
            year="2020",
            note="Una nota mia.",
            tags="treno, mattina",
            style_key="ambient",
            cover_origin="generated",
            cover_path="",
            shelf_ids=[shelf_id],
        )
        cover = self.lib.ensure_cover(work_id)
        self.assertTrue(Path(cover).is_file())
        self.assertEqual(self.lib.list_works("Finestrino", shelf_id=shelf_id)[0]["id"], work_id)
        self.lib.delete_shelf(shelf_id)
        self.assertIsNone(self.lib.get_shelf(shelf_id))
        self.assertIsNotNone(self.lib.get_work(work_id))
        self.lib.delete_work(work_id)
        self.assertIsNone(self.lib.get_work(work_id))
        self.assertFalse(Path(cover).is_file())
    def test_photo_roundtrip_and_zip(self) -> None:
        src = Path(self.tmp.name) / "scatto.jpg"
        Image.new("RGB", (40, 30), (180, 40, 40)).save(src, "JPEG")
        stored = self.lib.store_photo(src)
        self.assertTrue(stored.endswith(".png"))
        self.assertGreater(Path(stored).stat().st_size, 100)
        dest = Path(self.tmp.name) / "backup.zip"
        self.lib.export_zip(dest)
        with zipfile.ZipFile(dest) as archive:
            names = archive.namelist()
        self.assertIn("libreria.json", names)
        self.assertTrue(any(name.startswith("covers/") for name in names))
if __name__ == "__main__":
    unittest.main()