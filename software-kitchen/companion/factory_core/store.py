"""Transactional local state and an ordered event journal."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import re
import sqlite3


def now():
    return datetime.now(timezone.utc).isoformat()


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', value):
        raise ValueError('Job IDs use lowercase letters, digits and hyphens; start with a letter')
    return value


class Store:
    def __init__(self, root, create=False):
        self.root = Path(root).resolve()
        marker = self.root / '.software-kitchen-factory'
        if create:
            self.root.mkdir(parents=True, exist_ok=True)
            if not marker.exists() and any(self.root.iterdir()):
                raise ValueError('Use an empty directory or an existing factory root')
            marker.touch(exist_ok=True)
        if not marker.is_file() or (not create and not (self.root / 'factory.sqlite').is_file()):
            raise ValueError('Factory root does not exist; create a job first')
        self.db = sqlite3.connect(self.root / 'factory.sqlite', timeout=5, isolation_level=None)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL,
                at TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL,
                FOREIGN KEY(job_id) REFERENCES jobs(id));
        ''')

    def close(self):
        self.db.close()

    @contextmanager
    def lock(self):
        with (self.root / '.runner.lock').open('a') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError('Another runner owns this local factory root') from exc
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def create(self, job):
        with self.transaction():
            try:
                self.db.execute('INSERT INTO jobs VALUES (?, ?)', (job['id'], json.dumps(job)))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Job already exists; choose a new ID') from exc
            self._event(job['id'], 'created', {'kind': job['kind'], 'mode': 'SIMULATED'})

    def load(self, job_id):
        identifier(job_id)
        row = self.db.execute('SELECT data FROM jobs WHERE id=?', (job_id,)).fetchone()
        if not row:
            raise ValueError('Unknown job')
        return json.loads(row[0])

    def save(self, job, kind, detail):
        job['updated_at'] = now()
        with self.transaction():
            cursor = self.db.execute('UPDATE jobs SET data=? WHERE id=?', (json.dumps(job), job['id']))
            if cursor.rowcount != 1:
                raise ValueError('Cannot save an unknown job')
            self._event(job['id'], kind, detail)

    def _event(self, job_id, kind, detail):
        self.db.execute('INSERT INTO events(job_id,at,kind,detail) VALUES (?,?,?,?)',
                        (job_id, now(), kind, json.dumps(detail)))

    def events(self, job_id):
        self.load(job_id)
        return [{'seq': seq, 'at': at, 'kind': kind, 'detail': json.loads(detail)}
                for seq, at, kind, detail in self.db.execute(
                    'SELECT seq,at,kind,detail FROM events WHERE job_id=? ORDER BY seq', (job_id,))]

    def jobs(self):
        return [json.loads(row[0]) for row in self.db.execute('SELECT data FROM jobs ORDER BY id')]
