import json

from resources.db_connection import get_connection


def get_user_highlights(user_id: str) -> list[dict]:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT highlight_id, payload, updated_at, deleted_at
            FROM user_highlights
            WHERE user_id = ?
            """,
            (user_id,),
        )
        rows = cursor.fetchall()
        return [
            {
                "id": row[0],
                "highlight": row[1],
                "updatedAt": row[2].isoformat(),
                "deletedAt": row[3].isoformat() if row[3] else None,
            }
            for row in rows
        ]
    finally:
        connection.close()


def apply_user_highlight_changes(user_id: str, changes: list[dict]) -> None:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        for change in changes:
            cursor.execute(
                """
                INSERT INTO user_highlights (
                    user_id, highlight_id, payload, updated_at, deleted_at
                )
                VALUES (?, ?, ?::jsonb, ?, ?)
                ON CONFLICT (user_id, highlight_id) DO UPDATE SET
                    payload = EXCLUDED.payload,
                    updated_at = EXCLUDED.updated_at,
                    deleted_at = EXCLUDED.deleted_at
                WHERE user_highlights.updated_at <= EXCLUDED.updated_at
                """,
                (
                    user_id,
                    change["id"],
                    json.dumps(change["highlight"]
                               ) if change["highlight"] else None,
                    change["updatedAt"],
                    change["updatedAt"] if change["deleted"] else None,
                ),
            )
        connection.commit()
    finally:
        connection.close()
