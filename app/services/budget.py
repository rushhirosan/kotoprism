"""上流呼出予算。SQLite(WAL)で複数呼出分を原子的に予約する（AC-017/018/035）。
本文は保存しない。クライアント識別子は日次HMAC、48時間で削除。"""
import hashlib
import hmac
import sqlite3
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


class BudgetDenied(Exception):
    """code: BUDGET_EXCEEDED（全体上限） / RATE_LIMIT（クライアント上限）"""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Budget:
    def __init__(self, path, monthly, daily, client_daily, secret, now=None):
        self.limits = (monthly, daily, client_daily)
        self.secret = secret.encode()
        self.now = now or (lambda: datetime.now(JST))
        self.db = path
        with self._conn() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("CREATE TABLE IF NOT EXISTS totals(day TEXT PRIMARY KEY, n INTEGER NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS clients(day TEXT, client TEXT, n INTEGER NOT NULL, PRIMARY KEY(day, client))")

    def _conn(self):
        return sqlite3.connect(self.db, timeout=5, isolation_level=None)

    def client_id(self, ip, day):
        return hmac.new(self.secret, f"{day}|{ip}".encode(), hashlib.sha256).hexdigest()

    def reserve(self, ip, n):
        """n呼出分を送信前に予約。上限超過なら何も予約せず BudgetDenied。"""
        monthly, daily, per_client = self.limits
        t = self.now()
        day, month = t.strftime("%Y-%m-%d"), t.strftime("%Y-%m")
        cid = self.client_id(ip, day)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            m = c.execute("SELECT COALESCE(SUM(n),0) FROM totals WHERE day LIKE ?", (month + "%",)).fetchone()[0]
            d = c.execute("SELECT COALESCE(SUM(n),0) FROM totals WHERE day=?", (day,)).fetchone()[0]
            u = c.execute("SELECT COALESCE(SUM(n),0) FROM clients WHERE day=? AND client=?", (day, cid)).fetchone()[0]
            if m + n > monthly or d + n > daily:
                c.execute("ROLLBACK")
                raise BudgetDenied("BUDGET_EXCEEDED")
            if u + n > per_client:
                c.execute("ROLLBACK")
                raise BudgetDenied("RATE_LIMIT")
            c.execute("INSERT INTO totals(day,n) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET n=n+?", (day, n, n))
            c.execute("INSERT INTO clients(day,client,n) VALUES(?,?,?) ON CONFLICT(day,client) DO UPDATE SET n=n+?",
                      (day, cid, n, n))
            cutoff = (t - timedelta(hours=48)).strftime("%Y-%m-%d")
            c.execute("DELETE FROM clients WHERE day < ?", (cutoff,))
            c.execute("COMMIT")
        finally:
            c.close()
        return (day, cid)

    def release(self, token, n):
        """未送信の枠だけ解放。送信済みは失敗でも消費扱い。"""
        if n <= 0:
            return
        day, cid = token
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("UPDATE totals SET n=MAX(n-?,0) WHERE day=?", (n, day))
            c.execute("UPDATE clients SET n=MAX(n-?,0) WHERE day=? AND client=?", (n, day, cid))
            c.execute("COMMIT")
        finally:
            c.close()
