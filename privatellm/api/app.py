from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from privatellm.api.routes.articles import router as articles_router


def _init_db() -> None:
    """Create DB tables (simple bootstrap, no migrations)."""

    # Importing models ensures SQLAlchemy metadata is populated.
    from privatellm.config import Settings, load_env
    from privatellm.db import Base, create_engine_from_settings

    import privatellm.models  # noqa: F401

    load_env()
    settings = Settings.from_env()
    engine = create_engine_from_settings(settings)
    Base.metadata.create_all(bind=engine)

    # --- Best-effort schema upgrades (no Alembic in this project) ---
    # `create_all()` does NOT add new columns to existing tables.
    # We keep this extremely small: attempt to add the lifecycle columns used
    # by the articles dashboard. If DB doesn't support the SQL or permissions
    # are missing, we swallow errors so the app can still run.
    try:
        from sqlalchemy import text

        def _column_exists(conn, *, table: str, column: str) -> bool:
            # Works for MySQL and MariaDB.
            q = text(
                """
                SELECT COUNT(*) AS c
                FROM information_schema.columns
                WHERE table_schema = DATABASE()
                  AND table_name = :table
                  AND column_name = :column
                """
            )
            return int(conn.execute(q, {"table": table, "column": column}).scalar() or 0) > 0

        with engine.begin() as conn:
            # status
            if not _column_exists(conn, table="articles", column="status"):
                conn.execute(text("ALTER TABLE articles ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'active'"))

            # deleted_at
            if not _column_exists(conn, table="articles", column="deleted_at"):
                conn.execute(text("ALTER TABLE articles ADD COLUMN deleted_at DATETIME NULL"))

            # updated_at
            if not _column_exists(conn, table="articles", column="updated_at"):
                conn.execute(
                    text(
                        "ALTER TABLE articles ADD COLUMN updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
                    )
                )
    except Exception:
        # Best-effort only.
        pass


def create_app() -> FastAPI:
    app = FastAPI(title="privatellm", version="0.1.0")
    app.include_router(articles_router)

    # --- Minimal no-framework UI (served by FastAPI) ---
    # UI lives at: privatellm/ui (one level above this api package)
    ui_dir = Path(__file__).resolve().parents[1] / "ui"
    ui_static = ui_dir / "static"
    app.mount("/ui/static", StaticFiles(directory=str(ui_static)), name="ui-static")

    @app.get("/ui", include_in_schema=False)
    def ui_index() -> FileResponse:
        return FileResponse(str(ui_dir / "index.html"))

    @app.get("/ui/articles", include_in_schema=False)
    def ui_articles() -> FileResponse:
        return FileResponse(str(ui_dir / "articles.html"))

    @app.on_event("startup")
    def _startup() -> None:
        # Best-effort DB init; if DB isn't running, app can still serve generation endpoints.
        # We retry for a short period because MySQL container may need time to accept connections.
        import time

        last_err: Optional[Exception] = None
        for _ in range(30):
            try:
                _init_db()
                return
            except Exception as e:  # pragma: no cover
                last_err = e
                time.sleep(1)

        # If we still can't init, we swallow the error to keep the API alive.
        _ = last_err

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
