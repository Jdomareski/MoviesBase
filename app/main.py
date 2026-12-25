from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.config_store import ConfigStore
from app.repo import FilmeRepository
from app.ui_main import MainWindow
from app.ui_theme import apply_skin


def main() -> int:
    app = QApplication(sys.argv)

    base_dir = Path(__file__).resolve().parent.parent
    config_store = ConfigStore(base_dir / "config" / "preferences.json")
    cfg = config_store.load()

    apply_skin(app, cfg.skin)

    db_path = Path(cfg.folders.settings_dir) / "movie_collector.db"
    if not db_path.parent.exists():
        db_path = base_dir / "data" / "movie_collector.db"

    repo = FilmeRepository(db_path)
    window = MainWindow(config_store=config_store, repo=repo)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())    