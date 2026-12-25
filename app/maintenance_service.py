from __future__ import annotations

import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.text_formatters import normalize_for_compare


@dataclass
class OrphanScanResult:
    scanned_files: int
    referenced_files: int
    orphan_paths: list[Path]
    total_bytes: int


@dataclass
class DuplicateGroup:
    key: tuple[str, int | None]
    items: list[tuple[int, int, str, int | None, str]]  # (id, index_colecao, titulo, ano, capa_path)


class MaintenanceService:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def relink_images(self, old_prefix: str, new_prefix: str, *, verify_exists: bool = True) -> tuple[int, int]:
        """Atualiza prefixo de pastas em capa_path. Retorna (atualizados, em_falta)."""
        old_norm = str(Path(old_prefix)).rstrip("/\\")
        new_norm = str(Path(new_prefix)).rstrip("/\\")
        if not old_norm or not new_norm:
            return (0, 0)

        rows = self.conn.execute("SELECT id, capa_path FROM filmes WHERE capa_path != ''").fetchall()
        updated = 0
        missing = 0

        for row in rows:
            current = str(row["capa_path"])
            cur_norm = str(Path(current))
            if cur_norm.lower().startswith(old_norm.lower()):
                candidate = new_norm + cur_norm[len(old_norm):]
                self.conn.execute("UPDATE filmes SET capa_path = ? WHERE id = ?", (candidate, row["id"]))
                updated += 1
                if verify_exists and not Path(candidate).exists():
                    missing += 1

        self.conn.commit()
        return (updated, missing)

    def renumber_index(self, sort_column: str = "index_colecao", ascending: bool = True) -> int:
        """Recalcula index_colecao do zero sem alterar a chave primária técnica id."""
        allowed = {
            "index_colecao": "index_colecao",
            "titulo": "titulo COLLATE NOCASE",
            "genero": "genero COLLATE NOCASE",
            "localizacao": "localizacao COLLATE NOCASE",
            "ano": "COALESCE(ano, 9999)",
        }
        col_sql = allowed.get(sort_column, "index_colecao")
        dir_sql = "ASC" if ascending else "DESC"

        rows = self.conn.execute(f"SELECT id FROM filmes ORDER BY {col_sql} {dir_sql}, id ASC").fetchall()
        for idx, row in enumerate(rows):
            self.conn.execute("UPDATE filmes SET index_colecao = ? WHERE id = ?", (idx, row["id"]))
        self.conn.commit()
        return len(rows)

    def scan_orphan_images(self, images_dir: Path) -> OrphanScanResult:
        """Varredura segura (dry-run): não apaga nada."""
        if not images_dir.exists():
            return OrphanScanResult(0, 0, [], 0)

        exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
        disk_files = [
            p.resolve() for p in images_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in exts
        ]

        rows = self.conn.execute("SELECT capa_path FROM filmes WHERE capa_path != ''").fetchall()
        referenced = {Path(str(r["capa_path"])).resolve() for r in rows}

        orphans = [p for p in disk_files if p not in referenced]
        total_bytes = sum(p.stat().st_size for p in orphans if p.exists())
        return OrphanScanResult(
            scanned_files=len(disk_files),
            referenced_files=len(referenced),
            orphan_paths=orphans,
            total_bytes=total_bytes,
        )

    def quarantine_orphans(self, orphan_paths: list[Path], quarantine_dir: Path) -> int:
        """Move órfãs para quarentena em vez de excluir permanentemente."""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_root = quarantine_dir / f"quarentena_{stamp}"
        dest_root.mkdir(parents=True, exist_ok=True)

        moved = 0
        for src in orphan_paths:
            if src.exists() and src.is_file():
                target = dest_root / src.name
                if target.exists():
                    target = dest_root / f"{src.stem}_{moved}{src.suffix}"
                shutil.move(str(src), str(target))
                moved += 1
        return moved

    def find_duplicates_by_composite_key(self) -> list[DuplicateGroup]:
        """Agrupa por (titulo_norm, ano) para evitar falsos positivos de anos diferentes."""
        rows = self.conn.execute(
            "SELECT id, index_colecao, titulo, ano, capa_path FROM filmes ORDER BY titulo COLLATE NOCASE, ano"
        ).fetchall()

        buckets: dict[tuple[str, int | None], list[tuple[int, int, str, int | None, str]]] = {}
        for r in rows:
            titulo = str(r["titulo"])
            ano = int(r["ano"]) if r["ano"] is not None else None
            key = (normalize_for_compare(titulo), ano)
            buckets.setdefault(key, []).append(
                (int(r["id"]), int(r["index_colecao"]), titulo, ano, str(r["capa_path"] or ""))
            )

        return [
            DuplicateGroup(key=k, items=items)
            for k, items in buckets.items()
            if len(items) > 1
        ]