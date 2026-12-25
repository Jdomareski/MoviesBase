from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.repo import FilmeRepository
from app.services.maintenance_service import MaintenanceService
from app.text_formatters import alphabet_bucket_literal, capitalize_preserve_roman


class CoreTests(unittest.TestCase):
    def test_literal_articles_and_roman_numerals(self) -> None:
        self.assertEqual(alphabet_bucket_literal("A Casa Cinza"), "A")
        self.assertEqual(alphabet_bucket_literal("The Grey House"), "T")
        self.assertEqual(capitalize_preserve_roman("duna: parte ii"), "Duna: Parte II")

    def test_repo_and_maintenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "test.db"
            imgs_dir = root / "imgs"
            imgs_dir.mkdir()

            used_img = imgs_dir / "capa1.jpg"
            orphan_img = imgs_dir / "orfa.jpg"
            used_img.write_bytes(b"img")
            orphan_img.write_bytes(b"orphan")

            repo = FilmeRepository(db_path)
            try:
                repo.insert_filme("Filme X", ano=2020, capa_path=str(used_img))
                repo.insert_filme("Filme X", ano=2020, capa_path=str(used_img))
                repo.insert_filme("Filme X", ano=2024, capa_path="")

                assert repo.conn is not None
                svc = MaintenanceService(repo.conn)

                dups = svc.find_duplicates_by_composite_key()
                self.assertEqual(len(dups), 1)
                self.assertEqual(len(dups[0].items), 2)

                orphans = svc.scan_orphan_images(imgs_dir)
                self.assertEqual([p.name for p in orphans.orphan_paths], ["orfa.jpg"])

                moved = svc.quarantine_orphans(orphans.orphan_paths, root / "quarentena")
                self.assertEqual(moved, 1)
                self.assertFalse(orphan_img.exists())

                total = svc.renumber_index("titulo", ascending=True)
                self.assertEqual(total, repo.count_all())
            finally:
                repo.close()


if __name__ == "__main__":
    unittest.main()
