import sqlite3
from flask import g, has_app_context
from config import Config

_standalone_db = None

def get_db():
    """Opens a new database connection if there is none yet for the current application context or script."""
    if has_app_context():
        if 'db' not in g:
            g.db = sqlite3.connect(Config.DATABASE)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db
    else:
        global _standalone_db
        if _standalone_db is None:
            _standalone_db = sqlite3.connect(Config.DATABASE)
            _standalone_db.row_factory = sqlite3.Row
            _standalone_db.execute("PRAGMA foreign_keys = ON")
        return _standalone_db

def close_db(e=None):
    """Closes the database again at the end of the request."""
    if has_app_context():
        db = g.pop('db', None)
        if db is not None:
            db.close()
    else:
        global _standalone_db
        if _standalone_db is not None:
            _standalone_db.close()
            _standalone_db = None

def query_db(query, args=(), one=False):
    """Convenience helper to run select queries."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True):
    """Convenience helper to run INSERT/UPDATE/DELETE queries and return lastrowid."""
    db = get_db()
    cur = db.execute(query, args)
    if commit:
        db.commit()
    last_id = cur.lastrowid
    row_count = cur.rowcount
    cur.close()
    return last_id, row_count
