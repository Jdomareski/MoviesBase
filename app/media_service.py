from __future__ import annotations

import shutil
import uuid
from pathlib import Path


def import_cover_to_library(source_file: Path, images_dir: Path) -> Path:
    """Copia a imagem de capa para a pasta da biblioteca e retorna o caminho final."""
    if not source_file.exists() or not source_file.is_file():
        raise FileNotFoundError(f"Arquivo de capa não encontrado: {source_file}")

    images_dir.mkdir(parents=True, exist_ok=True)
    ext = source_file.suffix.lower() or ".jpg"
    stem = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in source_file.stem)
    stem = stem.strip("_") or "capa"

    target = images_dir / f"{stem}{ext}"
    if target.exists():
        target = images_dir / f"{stem}_{uuid.uuid4().hex[:8]}{ext}"

    shutil.copy2(source_file, target)
    return target