import sqlite3
import json
import time
from .paths import user_data_dir

_db_path = user_data_dir() / "repackr.db"


def init():
    con = sqlite3.connect(_db_path)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS games (
            id TEXT PRIMARY KEY,
            source TEXT,
            title TEXT,
            cover TEXT,
            description TEXT,
            size INTEGER,
            downloads TEXT,
            install TEXT,
            genres TEXT,
            fetched_at INTEGER
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS games_fts
        USING fts5(title, description, content="games", content_rowid="rowid");

        CREATE TABLE IF NOT EXISTS installed (
            id TEXT PRIMARY KEY,
            title TEXT,
            path TEXT,
            exe TEXT,
            installed_at INTEGER
        );
    """)
    cols = [r[1] for r in con.execute("PRAGMA table_info(games)").fetchall()]
    if "genres" not in cols:
        con.execute("ALTER TABLE games ADD COLUMN genres TEXT")
    con.commit()
    con.close()


def upsert_games(games: list):
    con = sqlite3.connect(_db_path)
    cur = con.cursor()
    for g in games:
        cur.execute("""
            INSERT OR REPLACE INTO games
            (id, source, title, cover, description, size, downloads, install, genres, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            g["id"], g["source"], g["title"], g.get("cover", ""),
            g.get("description", ""), g.get("size", 0),
            json.dumps(g.get("downloads", [])),
            json.dumps(g.get("install", {})),
            json.dumps(g.get("genres", [])),
            int(time.time())
        ))
    cur.execute("INSERT INTO games_fts(games_fts) VALUES('rebuild')")
    con.commit()
    con.close()


def search(query: str = "", genre: str = "", limit: int = 200) -> list:
    con = sqlite3.connect(_db_path)
    con.row_factory = sqlite3.Row
    params = []
    where = []

    if query.strip():
        sql = """SELECT g.* FROM games g
                 JOIN games_fts f ON g.rowid = f.rowid
                 WHERE games_fts MATCH ?"""
        params.append(query + "*")
        if genre and genre != "All":
            where.append("g.genres LIKE ?")
            params.append(f'%"{genre}"%')
    else:
        sql = "SELECT * FROM games"
        if genre and genre != "All":
            where.append("genres LIKE ?")
            params.append(f'%"{genre}"%')

    if where:
        if "WHERE" in sql:
            sql += " AND " + " AND ".join(where)
        else:
            sql += " WHERE " + " AND ".join(where)

    sql += " ORDER BY fetched_at DESC LIMIT ?"
    params.append(limit)

    rows = con.execute(sql, params).fetchall()
    con.close()

    out = []
    for r in rows:
        d = dict(r)
        d["downloads"] = json.loads(d["downloads"])
        d["install"] = json.loads(d["install"])
        d["genres"] = json.loads(d.get("genres") or "[]")
        out.append(d)
    return out


def installed_list() -> list:
    con = sqlite3.connect(_db_path)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT * FROM installed").fetchall()
    con.close()
    return [dict(r) for r in rows]


def mark_installed(game: dict, path: str, exe: str):
    con = sqlite3.connect(_db_path)
    con.execute("""
        INSERT OR REPLACE INTO installed (id, title, path, exe, installed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (game["id"], game["title"], path, exe, int(time.time())))
    con.commit()
    con.close()


def remove_installed(game_id: str):
    con = sqlite3.connect(_db_path)
    con.execute("DELETE FROM installed WHERE id=?", (game_id,))
    con.commit()
    con.close()
