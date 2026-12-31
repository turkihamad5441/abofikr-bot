import sqlite3
from pathlib import Path

DB_FILE = Path("abofikra.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                points INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                idea TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_id TEXT NOT NULL,
                target_name TEXT NOT NULL,
                reason TEXT NOT NULL,
                recorded_by TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS banned_users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                reason TEXT NOT NULL,
                banned_by TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS targets (
                key TEXT PRIMARY KEY,
                chat_id TEXT NOT NULL,
                title TEXT NOT NULL
            )
            """
        )
        conn.commit()


def set_target(key: str, chat_id: str, title: str) -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO targets (key, chat_id, title)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                chat_id = excluded.chat_id,
                title = excluded.title
            """,
            (key, chat_id, title),
        )
        conn.commit()


def get_targets() -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute("SELECT key, chat_id, title FROM targets ORDER BY key").fetchall()
        return [{"key": r["key"], "chat_id": r["chat_id"], "title": r["title"]} for r in rows]


def set_role(user_id: str, name: str, role: str) -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, name, role, points)
            VALUES (?, ?, ?, 0)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                role = excluded.role
            """,
            (user_id, name, role),
        )
        conn.commit()


def get_staff() -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT user_id, name, role, points FROM users WHERE role IN ('admin', 'mod') ORDER BY points DESC"
        ).fetchall()
        return [
            {"user_id": r["user_id"], "name": r["name"], "role": r["role"], "points": int(r["points"])}
            for r in rows
        ]


def add_idea_and_points(user_id: str, name: str, idea_text: str, points_reward: int = 10) -> tuple[int, int]:
    init_db()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO ideas (user_id, name, idea) VALUES (?, ?, ?)",
            (user_id, name, idea_text),
        )
        idea_id = int(cur.lastrowid)

        conn.execute(
            """
            INSERT INTO users (user_id, name, role, points)
            VALUES (?, ?, 'member', ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                points = users.points + excluded.points
            """,
            (user_id, name, points_reward),
        )

        row = conn.execute("SELECT points FROM users WHERE user_id = ?", (user_id,)).fetchone()
        new_points = int(row["points"]) if row else points_reward
        conn.commit()
        return idea_id, new_points


def edit_idea_text(user_id: str, idea_id: int, new_text: str) -> bool:
    init_db()
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE ideas SET idea = ? WHERE id = ? AND user_id = ?",
            (new_text, idea_id, user_id),
        )
        conn.commit()
        return cur.rowcount > 0


def get_user_ideas(user_id: str, limit: int = 5) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, idea FROM ideas WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [{"id": int(r["id"]), "idea": r["idea"]} for r in rows]


def set_user_points(user_id: str, name: str, points: int) -> int:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, name, role, points)
            VALUES (?, ?, COALESCE((SELECT role FROM users WHERE user_id = ?), 'member'), ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                points = excluded.points
            """,
            (user_id, name, user_id, points),
        )
        conn.commit()
        return points


def get_user_points(user_id: str) -> int:
    init_db()
    with get_connection() as conn:
        row = conn.execute("SELECT points FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return int(row["points"]) if row else 0


def get_user_rank(user_id: str) -> int | None:
    init_db()
    with get_connection() as conn:
        rows = conn.execute("SELECT user_id FROM users ORDER BY points DESC").fetchall()
        for idx, row in enumerate(rows, start=1):
            if str(row["user_id"]) == str(user_id):
                return idx
        return None


def get_top_users(limit: int = 5) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT name, role, points FROM users ORDER BY points DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"name": r["name"], "role": r["role"], "points": int(r["points"])} for r in rows]


def add_violation(target_id: str, target_name: str, reason: str, recorded_by: str) -> int:
    init_db()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO violations (target_id, target_name, reason, recorded_by) VALUES (?, ?, ?, ?)",
            (target_id, target_name, reason, recorded_by),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_violations(limit: int = 10) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, target_id, target_name, reason, recorded_by FROM violations ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "id": int(r["id"]),
                "target_id": r["target_id"],
                "target_name": r["target_name"],
                "reason": r["reason"],
                "recorded_by": r["recorded_by"],
            }
            for r in rows
        ]


def ban_user(user_id: str, name: str, reason: str, banned_by: str) -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO banned_users (user_id, name, reason, banned_by)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                reason = excluded.reason,
                banned_by = excluded.banned_by
            """,
            (user_id, name, reason, banned_by),
        )
        conn.commit()


def unban_user(user_id: str) -> bool:
    init_db()
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM banned_users WHERE user_id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0


def get_banned_users(limit: int = 15) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT user_id, name, reason, banned_by FROM banned_users LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "user_id": r["user_id"],
                "name": r["name"],
                "reason": r["reason"],
                "banned_by": r["banned_by"],
            }
            for r in rows
        ]
