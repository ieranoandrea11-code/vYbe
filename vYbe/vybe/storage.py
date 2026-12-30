"""Archivio locale: schede, scaffali e copertine. Nessun file audio."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import zipfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from vybe.covers import import_photo, paint_cover
from vybe.styles import get_style

SCHEMA = """
CREATE TABLE IF NOT EXISTS shelves (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    style_key TEXT NOT NULL,
    cover_path TEXT NOT NULL DEFAULT '',
    custom_genre TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS works (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT '',
    genre TEXT NOT NULL DEFAULT '',
    mood TEXT NOT NULL DEFAULT '',
    year TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '',
    style_key TEXT NOT NULL,
    cover_path TEXT NOT NULL DEFAULT '',
    cover_origin TEXT NOT NULL DEFAULT 'generated',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS shelf_works (
    shelf_id INTEGER NOT NULL,
    work_id INTEGER NOT NULL,
    PRIMARY KEY (shelf_id, work_id),
    FOREIGN KEY (shelf_id) REFERENCES shelves(id) ON DELETE CASCADE,
    FOREIGN KEY (work_id) REFERENCES works(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def app_support_dir() -> Path:
    env = os.environ.get("FLET_APP_STORAGE_DATA")
    if env:
        root = Path(env)
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        root = Path(os.environ.get("APPDATA", str(Path.home())))
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    path = root / "vYbe"
    (path / "covers").mkdir(parents=True, exist_ok=True)
    return path


class Library:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.covers = self.root / "covers"
        self.covers.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "vybe.db"

    @classmethod
    def default(cls) -> "Library":
        return cls(app_support_dir())

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(shelves)")}
            if "cover_path" not in cols:
                conn.execute("ALTER TABLE shelves ADD COLUMN cover_path TEXT NOT NULL DEFAULT ''")
            if "custom_genre" not in cols:
                conn.execute("ALTER TABLE shelves ADD COLUMN custom_genre TEXT NOT NULL DEFAULT ''")
        self.add_examples()

    def meta_get(self, key: str, default: str = "") -> str:
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def meta_set(self, key: str, value: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO meta(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def add_examples(self) -> int:
        """Inserisce scaffali e schede di prova, una volta sola. Le copertine sono disegnate."""
        if self.meta_get("examples") == "1":
            return 0
        existing_shelves = {shelf["name"]: shelf["id"] for shelf in self.list_shelves()}
        wanted_shelves = [
            ("Notte di fumo", "quando la casa è già buia", "jazz", 0),
            ("Luci basse", "per muoversi senza fretta", "elettronica", 1),
            ("Domenica lenta", "tardi, con la finestra aperta", "soul", 2),
            ("Carta e legno", "chitarre e voci vicine", "folk", 3),
        ]
        shelves: dict[str, int] = {}
        for name, subtitle, style_key, position in wanted_shelves:
            shelves[name] = existing_shelves.get(name) or self.create_shelf(
                name, subtitle, style_key, position=position
            )
        already = {(work["kind"], work["title"], work["artist"]) for work in self.list_works()}
        catalog = [
            ("album", "Kind of Blue", "Miles Davis", "jazz", "notte", "1959", "jazz", "Il disco che metto quando non voglio parlare.", "vinile, notte", ["Notte di fumo"]),
            ("album", "A Love Supreme", "John Coltrane", "jazz", "concentrazione", "1965", "jazz", "Per restare su una cosa sola.", "studio", ["Notte di fumo"]),
            ("artista", "Nina Simone", "", "jazz", "voce", "", "jazz", "La tengo come artista, non come un singolo disco.", "dal vivo", ["Notte di fumo", "Domenica lenta"]),
            ("album", "Discovery", "Daft Punk", "elettronica", "viaggio", "2001", "elettronica", "Luce artificiale, ma calda.", "macchina", ["Luci basse"]),
            ("album", "Kid A", "Radiohead", "elettronica", "pioggia", "2000", "elettronica", "Per quando la città è bagnata.", "notte", ["Luci basse"]),
            ("canzone", "Midnight City", "M83", "elettronica", "notte", "2011", "elettronica", "Una canzone, non l'album intero.", "guida", ["Luci basse"]),
            ("album", "What's Going On", "Marvin Gaye", "soul", "città", "1971", "soul", "Lo scaffale della domenica ci sta bene.", "vinile", ["Domenica lenta"]),
            ("album", "Blonde", "Frank Ocean", "soul", "intimità", "2016", "soul", "Da ascoltare basso, se la ascolti altrove.", "cuffie", ["Domenica lenta"]),
            ("album", "Blue", "Joni Mitchell", "folk", "malinconia", "1971", "folk", "Voce e stanza.", "chitarra", ["Carta e legno"]),
            ("album", "Pink Moon", "Nick Drake", "folk", "intimità", "1972", "folk", "Poche note, vicine.", "", ["Carta e legno"]),
            ("album", "Rumours", "Fleetwood Mac", "rock", "estate", "1977", "rock", "Sta nel catalogo, senza uno scaffale fisso.", "estate", []),
        ]
        added = 0
        for kind, title, artist, genre, mood, year, style_key, note, tags, shelf_names in catalog:
            if (kind, title, artist) in already:
                continue
            added += 1
            work_id = self.create_work(
                kind=kind,
                title=title,
                artist=artist,
                genre=genre,
                mood=mood,
                year=year,
                note=note,
                tags=tags,
                style_key=style_key,
                cover_origin="generated",
                cover_path="",
                shelf_ids=[shelves[name] for name in shelf_names],
            )
            self._paint(work_id)
        self.meta_set("examples", "1")
        return added

    def list_shelves(self, style_key: str | None = None) -> list[dict]:
        sql = "SELECT * FROM shelves"
        args: list[object] = []
        if style_key:
            sql += " WHERE style_key = ?"
            args.append(style_key)
        sql += " ORDER BY position ASC, id ASC"
        with self.connect() as conn:
            shelves = [dict(row) for row in conn.execute(sql, args)]
            for shelf in shelves:
                shelf["count"] = conn.execute(
                    "SELECT COUNT(*) AS n FROM shelf_works WHERE shelf_id = ?",
                    (shelf["id"],),
                ).fetchone()["n"]
                thumbs = conn.execute(
                    """
                    SELECT w.cover_path, w.title, w.style_key
                    FROM works w
                    JOIN shelf_works sw ON sw.work_id = w.id
                    WHERE sw.shelf_id = ?
                    ORDER BY w.title COLLATE NOCASE
                    LIMIT 3
                    """,
                    (shelf["id"],),
                )
                shelf["thumbs"] = [dict(row) for row in thumbs]
        return shelves

    def get_shelf(self, shelf_id: int) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM shelves WHERE id = ?", (shelf_id,)).fetchone()
        return dict(row) if row else None

    def create_shelf(
        self,
        name: str,
        subtitle: str,
        style_key: str,
        position: int | None = None,
        cover_path: str = "",
        custom_genre: str = "",
    ) -> int:
        if position is None:
            with self.connect() as conn:
                current = conn.execute("SELECT MIN(position) AS m FROM shelves").fetchone()["m"]
            position = 0 if current is None else int(current) - 1
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO shelves(name, subtitle, style_key, position, cover_path, custom_genre) VALUES(?, ?, ?, ?, ?, ?)",
                (name.strip(), subtitle.strip(), style_key, position, cover_path, custom_genre.strip()),
            )
            return int(cur.lastrowid)

    def update_shelf(
        self,
        shelf_id: int,
        name: str,
        subtitle: str,
        style_key: str,
        cover_path: str | None = None,
        custom_genre: str = "",
    ) -> None:
        with self.connect() as conn:
            if cover_path is None:
                conn.execute(
                    "UPDATE shelves SET name = ?, subtitle = ?, style_key = ?, custom_genre = ? WHERE id = ?",
                    (name.strip(), subtitle.strip(), style_key, custom_genre.strip(), shelf_id),
                )
            else:
                conn.execute(
                    "UPDATE shelves SET name = ?, subtitle = ?, style_key = ?, cover_path = ?, custom_genre = ? WHERE id = ?",
                    (name.strip(), subtitle.strip(), style_key, cover_path, custom_genre.strip(), shelf_id),
                )

    def delete_shelf(self, shelf_id: int) -> None:
        shelf = self.get_shelf(shelf_id)
        if shelf:
            self._delete_cover_file(shelf.get("cover_path") or "")
        with self.connect() as conn:
            conn.execute("DELETE FROM shelves WHERE id = ?", (shelf_id,))

    def list_works(self, query: str = "", kind: str | None = None, shelf_id: int | None = None) -> list[dict]:
        clauses: list[str] = []
        args: list[object] = []
        text = query.strip()
        if text:
            like = f"%{text}%"
            clauses.append("(title LIKE ? OR artist LIKE ? OR genre LIKE ? OR mood LIKE ? OR tags LIKE ?)")
            args.extend([like, like, like, like, like])
        if kind:
            clauses.append("kind = ?")
            args.append(kind)
        if shelf_id is not None:
            clauses.append("id IN (SELECT work_id FROM shelf_works WHERE shelf_id = ?)")
            args.append(shelf_id)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        with self.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM works{where} ORDER BY title COLLATE NOCASE",
                args,
            )
            return [dict(row) for row in rows]

    def get_work(self, work_id: int) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
            if not row:
                return None
            work = dict(row)
            links = conn.execute(
                "SELECT shelf_id FROM shelf_works WHERE work_id = ?",
                (work_id,),
            )
            work["shelf_ids"] = [int(item["shelf_id"]) for item in links]
        return work

    def create_work(
        self,
        *,
        kind: str,
        title: str,
        artist: str,
        genre: str,
        mood: str,
        year: str,
        note: str,
        tags: str,
        style_key: str,
        cover_origin: str,
        cover_path: str,
        shelf_ids: list[int],
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO works(
                    kind, title, artist, genre, mood, year, note, tags,
                    style_key, cover_path, cover_origin
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    kind,
                    title.strip(),
                    artist.strip(),
                    genre.strip(),
                    mood.strip(),
                    year.strip(),
                    note.strip(),
                    tags.strip(),
                    style_key,
                    cover_path,
                    cover_origin,
                ),
            )
            work_id = int(cur.lastrowid)
            conn.executemany(
                "INSERT OR IGNORE INTO shelf_works(shelf_id, work_id) VALUES(?, ?)",
                [(shelf_id, work_id) for shelf_id in shelf_ids],
            )
            return work_id

    def update_work(self, work_id: int, **fields: object) -> None:
        shelf_ids = fields.pop("shelf_ids", None)
        columns = [
            "kind",
            "title",
            "artist",
            "genre",
            "mood",
            "year",
            "note",
            "tags",
            "style_key",
            "cover_path",
            "cover_origin",
        ]
        sets = []
        args: list[object] = []
        for column in columns:
            if column in fields:
                sets.append(f"{column} = ?")
                value = fields[column]
                args.append(value.strip() if isinstance(value, str) else value)
        with self.connect() as conn:
            if sets:
                args.append(work_id)
                conn.execute(f"UPDATE works SET {', '.join(sets)} WHERE id = ?", args)
            if shelf_ids is not None:
                conn.execute("DELETE FROM shelf_works WHERE work_id = ?", (work_id,))
                conn.executemany(
                    "INSERT OR IGNORE INTO shelf_works(shelf_id, work_id) VALUES(?, ?)",
                    [(int(shelf_id), work_id) for shelf_id in shelf_ids],  # type: ignore[union-attr]
                )

    def delete_work(self, work_id: int) -> None:
        work = self.get_work(work_id)
        if not work:
            return
        self._delete_cover_file(work.get("cover_path") or "")
        with self.connect() as conn:
            conn.execute("DELETE FROM works WHERE id = ?", (work_id,))

    def shelves_for(self, work_id: int) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT s.* FROM shelves s
                JOIN shelf_works sw ON sw.shelf_id = s.id
                WHERE sw.work_id = ?
                ORDER BY s.position ASC, s.id ASC
                """,
                (work_id,),
            )
            return [dict(row) for row in rows]

    def ensure_cover(self, work_id: int) -> str:
        work = self.get_work(work_id)
        if not work:
            return ""
        if work["cover_origin"] == "photo" and work["cover_path"] and Path(work["cover_path"]).is_file():
            return work["cover_path"]
        return self._paint(work_id)

    def _paint(self, work_id: int) -> str:
        work = self.get_work(work_id)
        if not work:
            return ""
        dest = self.covers / f"gen_{work_id}.png"
        previous = work.get("cover_path") or ""
        if previous and previous != str(dest) and work["cover_origin"] != "photo":
            self._delete_cover_file(previous)
        paint_cover(dest, work["title"], get_style(work["style_key"]))
        with self.connect() as conn:
            conn.execute(
                "UPDATE works SET cover_path = ?, cover_origin = 'generated' WHERE id = ?",
                (str(dest), work_id),
            )
        return str(dest)

    def store_photo(self, src: Path) -> str:
        dest = self.covers / f"photo_{src.stem}_{os.urandom(3).hex()}.png"
        import_photo(src, dest)
        return str(dest)

    def preview_cover(self, title: str, style_key: str) -> str:
        self.clear_previews()
        dest = self.covers / f"_preview_{os.urandom(4).hex()}.png"
        paint_cover(dest, title or "vYbe", get_style(style_key))
        return str(dest)

    def clear_previews(self) -> None:
        for path in self.covers.glob("_preview_*.png"):
            path.unlink(missing_ok=True)

    def discard_cover(self, path: str) -> None:
        self._delete_cover_file(path)

    def _delete_cover_file(self, path: str) -> None:
        if not path:
            return
        file = Path(path)
        try:
            file.resolve().relative_to(self.covers.resolve())
        except ValueError:
            return
        if file.name.startswith("_preview_"):
            return
        file.unlink(missing_ok=True)

    def export_zip(self, dest: Path) -> Path:
        if dest.suffix.lower() != ".zip":
            dest = dest.parent / f"{dest.name}.zip"
        payload = {
            "app": "vYbe",
            "note": "Solo testi e copertine. Nessun audio.",
            "shelves": self.list_shelves(),
            "works": self.list_works(),
        }
        for shelf in payload["shelves"]:
            shelf.pop("thumbs", None)
        dest.parent.mkdir(parents=True, exist_ok=True)
        temporary = dest.with_name(dest.name + ".partial")
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("libreria.json", json.dumps(payload, ensure_ascii=False, indent=2))
            seen: set[str] = set()
            for work in payload["works"]:
                cover = work.get("cover_path") or ""
                if not cover or cover in seen:
                    continue
                file = Path(cover)
                if file.is_file() and not file.name.startswith("_"):
                    archive.write(file, f"covers/{file.name}")
                    seen.add(cover)
        temporary.replace(dest)
        return dest
