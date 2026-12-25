from __future__ import annotations

import sqlite3
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


@dataclass
class LinkCheckResult:
    filme_id: int
    titulo: str
    url: str
    ok: bool
    status: str


class MetadataProvider(Protocol):
    name: str

    def fetch_rating_votes(self, titulo: str, ano: int | None) -> tuple[float | None, int | None]:
        ...


class MetadataUpdaterService:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def check_trailer_links(self, timeout_sec: float = 5.0) -> list[LinkCheckResult]:
        rows = self.conn.execute(
            "SELECT id, titulo, trailer_url FROM filmes WHERE TRIM(trailer_url) != ''"
        ).fetchall()
        results: list[LinkCheckResult] = []

        for r in rows:
            url = str(r["trailer_url"]).strip()
            ok = False
            status = "erro"
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "MovieCollector/1.0"})
                with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                    code = getattr(resp, "status", 200)
                    ok = 200 <= code < 400
                    status = f"HTTP {code}"
            except urllib.error.HTTPError as exc:
                status = f"HTTP {exc.code}"
            except Exception as exc:
                status = type(exc).__name__

            results.append(
                LinkCheckResult(
                    filme_id=int(r["id"]),
                    titulo=str(r["titulo"]),
                    url=url,
                    ok=ok,
                    status=status,
                )
            )
        return results
