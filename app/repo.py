from __future__ import annotations

import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from app.text_formatters import (
    alphabet_bucket_literal,
    capitalize_preserve_roman,
    normalize_for_compare,
)


@dataclass
class FilmeRecord:
    id: int
    index_colecao: int
    titulo: str
    ano: int | None
    genero: str
    localizacao: str
    formato: str
    duracao_min: int | None
    visto: bool
    capa_path: str
    trailer_url: str
    data_aquisicao: str


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS filmes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    index_colecao INTEGER NOT NULL DEFAULT 0,
    titulo TEXT NOT NULL,
    titulo_norm TEXT NOT NULL DEFAULT '',
    primeira_letra TEXT NOT NULL DEFAULT '#',
    ano INTEGER,
    genero TEXT NOT NULL DEFAULT 'Sem Género',
    localizacao TEXT NOT NULL DEFAULT 'Novo',
    formato TEXT NOT NULL DEFAULT 'MKV',
    duracao_min INTEGER,
    visto INTEGER NOT NULL DEFAULT 1,
    capa_path TEXT NOT NULL DEFAULT '',
    trailer_url TEXT NOT NULL DEFAULT '',
    data_aquisicao TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_filmes_index_colecao ON filmes(index_colecao);
CREATE INDEX IF NOT EXISTS idx_filmes_letra ON filmes(primeira_letra);
"""


class FilmeRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn: sqlite3.Connection | None = None
        self.open(db_path)

    def open(self, db_path: Path) -> None:
        if self.conn is not None:
            self.conn.close()
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._ensure_schema()
        if self.count_all() == 0:
            self._seed_demo_data()

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def _ensure_schema(self) -> None:
        assert self.conn is not None
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def schema_columns(self) -> list[str]:
        assert self.conn is not None
        rows = self.conn.execute("PRAGMA table_info(filmes)").fetchall()
        return [str(r["name"]) for r in rows]

    def backup(self, backup_dir: Path, tag: str = "manual") -> Path:
        assert self.conn is not None
        self.conn.commit()
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = backup_dir / f"{self.db_path.stem}_{tag}_{stamp}{self.db_path.suffix}"
        shutil.copy2(self.db_path, dest)
        return dest

    def save_as(self, dest_path: Path, backup_dir: Path | None = None) -> None:
        assert self.conn is not None
        self.conn.commit()
        if backup_dir is not None:
            self.backup(backup_dir, tag="before_save_as")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.db_path, dest_path)
        self.open(dest_path)

    def count_all(self) -> int:
        assert self.conn is not None
        row = self.conn.execute("SELECT COUNT(*) AS c FROM filmes").fetchone()
        return int(row["c"]) if row else 0

    def insert_filme(
        self,
        titulo: str,
        *,
        ano: int | None = None,
        genero: str = "Sem Género",
        localizacao: str = "Novo",
        formato: str = "MKV",
        duracao_min: int | None = None,
        visto: bool = True,
        capa_path: str = "",
        trailer_url: str = "",
        data_aquisicao: str = "",
        auto_acquisition_date: bool = True,
    ) -> int:
        assert self.conn is not None
        titulo_limpo = capitalize_preserve_roman(titulo.strip())
        titulo_norm = normalize_for_compare(titulo_limpo)
        letra = alphabet_bucket_literal(titulo_limpo)
        acq = data_aquisicao or (datetime.now().strftime("%Y-%m-%d") if auto_acquisition_date else "")

        max_row = self.conn.execute("SELECT COALESCE(MAX(index_colecao), -1) AS m FROM filmes").fetchone()
        next_idx = int(max_row["m"]) + 1 if max_row else 0

        cur = self.conn.execute(
            """
            INSERT INTO filmes (
                index_colecao, titulo, titulo_norm, primeira_letra, ano,
                genero, localizacao, formato, duracao_min, visto,
                capa_path, trailer_url, data_aquisicao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                next_idx,
                titulo_limpo,
                titulo_norm,
                letra,
                ano,
                genero.strip() or "Sem Género",
                localizacao.strip() or "Novo",
                formato.strip() or "MKV",
                duracao_min,
                1 if visto else 0,
                capa_path,
                trailer_url,
                acq,
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def delete_filme(self, filme_id: int) -> None:
        assert self.conn is not None
        self.conn.execute("DELETE FROM filmes WHERE id = ?", (filme_id,))
        self.conn.commit()

    def build_tree_counts(self, tree_mode: str) -> list[tuple[tuple[str, ...], int]]:
        assert self.conn is not None
        rows = self.conn.execute(
            "SELECT localizacao, genero, primeira_letra FROM filmes"
        ).fetchall()
        counts: dict[tuple[str, ...], int] = {}
        for r in rows:
            loc = str(r["localizacao"] or "Novo")
            gen = str(r["genero"] or "Sem Género")
            let = str(r["primeira_letra"] or "#")
            if tree_mode == "genero_localizacao":
                key = (gen, loc)
            elif tree_mode == "localizacao_genero":
                key = (loc, gen)
            else:
                key = (loc, gen, let)
            counts[key] = counts.get(key, 0) + 1
        return sorted(counts.items(), key=lambda item: item[0])

    def list_filmes(
        self,
        *,
        tree_mode: str = "localizacao_genero_letra",
        path_filter: tuple[str, ...] = (),
        letter_filter: str = "TODOS",
        search_text: str = "",
        order_by: str = "index_colecao ASC",
    ) -> list[FilmeRecord]:
        assert self.conn is not None
        clauses: list[str] = []
        params: list[Any] = []

        if path_filter:
            if tree_mode == "genero_localizacao":
                fields = ("genero", "localizacao")
            elif tree_mode == "localizacao_genero":
                fields = ("localizacao", "genero")
            else:
                fields = ("localizacao", "genero", "primeira_letra")
            for field_name, val in zip(fields, path_filter):
                clauses.append(f"{field_name} = ?")
                params.append(val)

        if letter_filter and letter_filter != "TODOS":
            clauses.append("primeira_letra = ?")
            params.append(letter_filter)

        if search_text.strip():
            clauses.append("titulo_norm LIKE ?")
            params.append(f"%{normalize_for_compare(search_text)}%")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        allowed_orders = {
            "index_colecao ASC",
            "index_colecao DESC",
            "titulo COLLATE NOCASE ASC",
            "titulo COLLATE NOCASE DESC",
            "ano DESC",
            "ano ASC",
        }
        order_sql = order_by if order_by in allowed_orders else "index_colecao ASC"

        sql = f"""
            SELECT id, index_colecao, titulo, ano, genero, localizacao, formato,
                   duracao_min, visto, capa_path, trailer_url, data_aquisicao
            FROM filmes
            {where_sql}
            ORDER BY {order_sql}
        """
        rows = self.conn.execute(sql, params).fetchall()
        return [
            FilmeRecord(
                id=int(r["id"]),
                index_colecao=int(r["index_colecao"]),
                titulo=str(r["titulo"]),
                ano=int(r["ano"]) if r["ano"] is not None else None,
                genero=str(r["genero"]),
                localizacao=str(r["localizacao"]),
                formato=str(r["formato"]),
                duracao_min=int(r["duracao_min"]) if r["duracao_min"] is not None else None,
                visto=bool(r["visto"]),
                capa_path=str(r["capa_path"] or ""),
                trailer_url=str(r["trailer_url"] or ""),
                data_aquisicao=str(r["data_aquisicao"] or ""),
            )
            for r in rows
        ]

    def _seed_demo_data(self) -> None:
        samples = [
            ("A Casa Cinza", 2021, "Suspense", "Novo", "MKV", 112, True, "https://www.youtube.com/results?search_query=A+Casa+Cinza+trailer"),
            ("The Grey House", 2019, "Terror", "05 - Terror", "MKV", 98, True, ""),
            ("Duna: Parte II", 2024, "Ficção", "09 - Ficção", "MKV", 166, True, ""),
            ("O Último Duelo", 2021, "Drama", "01 - Drama", "MKV", 152, False, ""),
        ]
        for titulo, ano, gen, loc, fmt, dur, visto, url in samples:
            self.insert_filme(
                titulo,
                ano=ano,
                genero=gen,
                localizacao=loc,
                formato=fmt,
                duracao_min=dur,
                visto=visto,
                trailer_url=url,
            )