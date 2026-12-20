"""Optional cutover gate for new Streamlit games; disabled by default."""

import os
import stat


def ensure_new_games_allowed() -> None:
    """Reject new rooms and starts while the configured drain marker exists.

    The marker path must be configured before a drain. Creating or removing the
    marker then changes the decision without restarting this process. A static
    environment flag is also supported for platforms without file access. When
    configured, a separate database control is checked on every new action.
    """
    value = os.getenv("THORAJIT_DRAIN_NEW_GAMES", "").strip().lower()
    if value not in ("", "0", "false", "1", "true"):
        raise ValueError("New games are temporarily unavailable.")
    draining = value in ("1", "true")
    marker = os.getenv("THORAJIT_DRAIN_MARKER", "").strip()
    if marker and not draining:
        try:
            if not os.path.isabs(marker) or not stat.S_ISDIR(os.stat(os.path.dirname(marker)).st_mode):
                raise ValueError("New games are temporarily unavailable.")
        except OSError:
            raise ValueError("New games are temporarily unavailable.") from None
        try:
            os.stat(marker)
            draining = True
        except FileNotFoundError:
            pass
        except OSError:
            raise ValueError("New games are temporarily unavailable.") from None
    database_url = os.getenv("THORAJIT_DRAIN_DATABASE_URL", "").strip()
    if database_url and not draining:
        # A configured but unavailable control must never silently admit games.
        try:
            import psycopg
            with psycopg.connect(database_url, connect_timeout=3) as connection:
                connection.execute("SET statement_timeout = '3s'")
                row = connection.execute("SELECT draining FROM migration_controls WHERE control_id = %s", ("streamlit",)).fetchone()
            if row is None or type(row[0]) is not bool:
                raise ValueError("Invalid migration control")
            draining = row[0]
        except Exception:
            raise ValueError("New games are temporarily unavailable. Try again later.") from None
    if draining:
        raise ValueError("New games are temporarily unavailable while the game moves to a new home.")
