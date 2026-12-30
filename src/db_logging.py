"""SQLite-backed logging for homepage_app, darknesses, snes, and Makefile tasks."""
# pylint: disable=line-too-long, too-many-arguments, too-many-positional-arguments, broad-exception-caught, protected-access

import logging
import os
import sqlite3
import sys
import threading
import traceback
from contextlib import closing
from datetime import datetime, timezone

DEFAULT_DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'db.sqlite3')
)


def _ensure_log_table(db_path):
    """Create the app_log table if it does not already exist."""
    try:
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        with closing(sqlite3.connect(db_path, timeout=30)) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS app_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        level TEXT NOT NULL,
                        logger_name TEXT NOT NULL,
                        message TEXT NOT NULL,
                        module TEXT,
                        func_name TEXT,
                        line_no INTEGER
                    )
                    """
                )
                conn.execute("CREATE INDEX IF NOT EXISTS ix_app_log_timestamp ON app_log (timestamp)")
                conn.execute("CREATE INDEX IF NOT EXISTS ix_app_log_level ON app_log (level)")
                conn.execute("CREATE INDEX IF NOT EXISTS ix_app_log_logger_name ON app_log (logger_name)")
    except Exception:
        pass


def write_log_entry(logger_name, level, message, db_path=None, module=None, func_name=None, line_no=None):
    """Insert a single log record directly into the SQLite app_log table."""
    try:
        target_db = db_path or DEFAULT_DB_PATH
        _ensure_log_table(target_db)
        ts = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(target_db, timeout=30)) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            with conn:
                conn.execute(
                    """
                    INSERT INTO app_log (timestamp, level, logger_name, message, module, func_name, line_no)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ts, level, logger_name, message, module, func_name, line_no),
                )
    except Exception:
        pass


class SQLiteLogHandler(logging.Handler):
    """Python logging.Handler that persists log records to the shared SQLite database."""

    def __init__(self, db_path=None, level=logging.INFO):
        super().__init__(level=level)
        self.db_path = db_path or DEFAULT_DB_PATH
        self._initialized = False

    def emit(self, record):
        try:
            if not self._initialized:
                _ensure_log_table(self.db_path)
                self._initialized = True
            msg = self.format(record)
            write_log_entry(
                logger_name=record.name,
                level=record.levelname,
                message=msg,
                db_path=self.db_path,
                module=record.module,
                func_name=record.funcName,
                line_no=record.lineno,
            )
        except Exception:
            self.handleError(record)


def configure_logging(app, db=None):
    """Configure SQLite + console logging for homepage_app, darknesses, and snes."""
    uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if uri.startswith('sqlite:///'):
        db_path = uri[len('sqlite:///'):]
    else:
        db_path = DEFAULT_DB_PATH

    _ensure_log_table(db_path)

    if db is not None:
        _define_app_log_model(db)

    formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')

    for name in ('homepage_app', 'darknesses', 'gangwar', 'snes', 'passenger_wsgi', 'werkzeug', app.logger.name):
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        logger.propagate = False

        has_sqlite = any(isinstance(h, SQLiteLogHandler) and h.db_path == db_path for h in logger.handlers)
        if not has_sqlite:
            sql_handler = SQLiteLogHandler(db_path=db_path, level=logging.INFO)
            sql_handler.setFormatter(logging.Formatter('%(message)s'))
            logger.addHandler(sql_handler)

        has_stream = any(isinstance(h, logging.StreamHandler) and not isinstance(h, SQLiteLogHandler) for h in logger.handlers)
        if not has_stream:
            stream_handler = logging.StreamHandler()
            stream_handler.setLevel(logging.INFO)
            stream_handler.setFormatter(formatter)
            logger.addHandler(stream_handler)

    _install_exception_hooks(db_path)

    return db_path


def _install_exception_hooks(db_path):
    """Ensure uncaught main-thread and worker-thread exceptions are logged to SQLite."""
    if getattr(sys, '_sqlite_excepthook_installed', False):
        return

    original_excepthook = sys.excepthook

    def sqlite_excepthook(exc_type, exc_value, exc_tb):
        if not issubclass(exc_type, KeyboardInterrupt):
            tb_text = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
            try:
                write_log_entry(
                    logger_name='homepage_app',
                    level='CRITICAL',
                    message=f'Uncaught exception:\n{tb_text}',
                    db_path=db_path,
                    module='sys.excepthook',
                )
            except Exception:
                pass
        original_excepthook(exc_type, exc_value, exc_tb)

    sys.excepthook = sqlite_excepthook

    original_thread_excepthook = threading.excepthook

    def sqlite_thread_excepthook(args):
        tb_text = ''.join(
            traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)
        )
        try:
            write_log_entry(
                logger_name='homepage_app',
                level='ERROR',
                message=f'Uncaught thread exception in {args.thread}:\n{tb_text}',
                db_path=db_path,
                module='threading.excepthook',
            )
        except Exception:
            pass
        original_thread_excepthook(args)

    threading.excepthook = sqlite_thread_excepthook
    sys._sqlite_excepthook_installed = True


def _define_app_log_model(db):
    """Register the AppLog SQLAlchemy model once on the shared db metadata."""
    if 'app_log' in db.metadata.tables:
        return db.metadata.tables['app_log']

    class AppLog(db.Model):
        """SQLAlchemy model mapping to the app_log table in db.sqlite3."""

        __tablename__ = 'app_log'
        __table_args__ = {'extend_existing': True}

        id = db.Column(db.Integer, primary_key=True)
        timestamp = db.Column(db.String(64), nullable=False, index=True)
        level = db.Column(db.String(20), nullable=False, index=True)
        logger_name = db.Column(db.String(100), nullable=False, index=True)
        message = db.Column(db.Text, nullable=False)
        module = db.Column(db.String(100), nullable=True)
        func_name = db.Column(db.String(100), nullable=True)
        line_no = db.Column(db.Integer, nullable=True)

    return AppLog
