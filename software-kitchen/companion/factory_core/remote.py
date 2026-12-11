"""An idempotent fake PR service; never talks to GitHub."""
import sqlite3


class FakeRemote:
    def __init__(self, root):
        self.db = sqlite3.connect(root / 'remote.sqlite')
        self.db.row_factory = sqlite3.Row
        self.db.execute('''CREATE TABLE IF NOT EXISTS prs (
            number INTEGER PRIMARY KEY AUTOINCREMENT, job_key TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL, base TEXT NOT NULL, status TEXT NOT NULL,
            approved_source TEXT, approved_base TEXT, actor TEXT)''')
        self.db.commit()

    def close(self):
        self.db.close()

    def get(self, job_key):
        row = self.db.execute('SELECT * FROM prs WHERE job_key=?', (job_key,)).fetchone()
        return dict(row) if row else None

    def ensure_pr(self, job_key, source, base='teaching-base-v1'):
        with self.db:
            row = self.get(job_key)
            if not row:
                self.db.execute('INSERT INTO prs(job_key,source,base,status) VALUES (?,?,?,?)',
                                (job_key, source, base, 'OPEN'))
            elif row['status'] != 'OPEN':
                if row['source'] != source or row['base'] != base:
                    raise ValueError('Cannot revise a merged fake PR')
            elif row['source'] != source or row['base'] != base:
                self.db.execute('''UPDATE prs SET source=?,base=?,approved_source=NULL,
                    approved_base=NULL,actor=NULL WHERE job_key=?''', (source, base, job_key))
        return self.get(job_key)

    def approve(self, job_key, source, base, actor):
        row = self.get(job_key)
        if not row or row['status'] != 'OPEN' or (row['source'], row['base']) != (source, base):
            raise ValueError('Approval needs the current open fake PR source and base')
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError('A simulated approver label is required')
        with self.db:
            self.db.execute('UPDATE prs SET approved_source=?,approved_base=?,actor=? WHERE job_key=?',
                            (source, base, actor.strip(), job_key))
        return self.get(job_key)

    def merge(self, job_key, source, base):
        row = self.get(job_key)
        if not row or (row['source'], row['base'], row['approved_source'], row['approved_base']) != (source, base, source, base):
            raise ValueError('Fake PR lacks approval for its current source and base')
        if row['status'] not in ('OPEN', 'MERGED'):
            raise ValueError('Fake PR cannot merge from this state')
        with self.db:
            self.db.execute("UPDATE prs SET status='MERGED' WHERE job_key=?", (job_key,))
        return self.get(job_key)
