"""Repositorio de partidas. Una instancia de Streamlit, SQLite compartido."""
from contextlib import contextmanager
import sqlite3, time, secrets, json
from banco import BANK, sequence, SCALES

DURATION = 60
COUNTDOWN = 3

class GameError(Exception):
    pass

class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.db() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript("""
            CREATE TABLE IF NOT EXISTS rooms(
                code TEXT PRIMARY KEY, host TEXT NOT NULL, created REAL NOT NULL,
                start REAL, sequence TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS players(
                token TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES rooms(code) ON DELETE CASCADE,
                name TEXT NOT NULL, normalized TEXT NOT NULL, UNIQUE(code, normalized)
            );
            CREATE TABLE IF NOT EXISTS answers(
                token TEXT NOT NULL REFERENCES players(token) ON DELETE CASCADE,
                idx INTEGER NOT NULL, question INTEGER NOT NULL, choice TEXT NOT NULL,
                correct INTEGER NOT NULL, answered REAL NOT NULL, PRIMARY KEY(token, idx)
            );
            """)

    @contextmanager
    def db(self, write=False):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            if write: c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def create(self):
        with self.db(True) as c:
            c.execute("DELETE FROM rooms WHERE created < ?", (time.time()-86400,))
            for _ in range(50):
                code = f"{secrets.randbelow(900000)+100000:06}"
                host = secrets.token_urlsafe(24)
                if not c.execute("SELECT 1 FROM rooms WHERE code=?", (code,)).fetchone():
                    c.execute("INSERT INTO rooms VALUES(?,?,?,?,?)", (code,host,time.time(),None,json.dumps(sequence())))
                    return code,host
            raise GameError("No se pudo generar un código. Inténtalo de nuevo.")

    def join(self, code, name):
        name = " ".join(name.split())
        if not 1<=len(name)<=28:
            raise GameError("Escribe un nombre o alias de 1 a 28 caracteres.")
        with self.db(True) as c:
            room=c.execute("SELECT * FROM rooms WHERE code=?", (code,)).fetchone()
            if not room: raise GameError("No existe esa partida.")
            if room["start"] is not None: raise GameError("La partida ya ha comenzado.")
            if c.execute("SELECT 1 FROM players WHERE code=? AND normalized=?", (code,name.casefold())).fetchone():
                raise GameError("Ese nombre ya está en uso. Elige otro alias.")
            token=secrets.token_urlsafe(24)
            c.execute("INSERT INTO players VALUES(?,?,?,?)",(token,code,name,name.casefold()))
            return token

    def leave(self, code, token):
        with self.db(True) as c:
            c.execute("DELETE FROM players WHERE code=? AND token=? AND EXISTS(SELECT 1 FROM rooms WHERE code=? AND start IS NULL)", (code,token,code))

    def start(self, code, host):
        with self.db(True) as c:
            room=c.execute("SELECT * FROM rooms WHERE code=? AND host=?", (code,host)).fetchone()
            if not room: raise GameError("No tienes permiso para iniciar esta partida.")
            if room["start"] is not None: raise GameError("La partida ya ha comenzado.")
            if not c.execute("SELECT 1 FROM players WHERE code=?", (code,)).fetchone(): raise GameError("Espera a que entre algún participante.")
            c.execute("UPDATE rooms SET start=? WHERE code=?", (time.time()+COUNTDOWN,code))

    @staticmethod
    def phase(start, now=None):
        now=time.time() if now is None else now
        if start is None: return "waiting"
        if now<start: return "countdown"
        if now<start+DURATION: return "active"
        return "finished"

    def snapshot(self, code, token, host=False):
        with self.db() as c:
            room=c.execute("SELECT * FROM rooms WHERE code=?", (code,)).fetchone()
            if not room: raise GameError("La partida ya no está disponible.")
            player=c.execute("SELECT * FROM players WHERE code=? AND token=?", (code,token)).fetchone() if not host else None
            if (host and not secrets.compare_digest(room["host"],token)) or (not host and not player):
                raise GameError("No se reconoce tu sesión.")
            now=time.time()
            data={"phase": self.phase(room["start"],now),"start":room["start"],"now":now}
            if host:
                data["players"]=[dict(r) for r in c.execute("""
                  SELECT p.name, COUNT(a.idx) AS total, COALESCE(SUM(a.correct),0) AS correct
                  FROM players p LEFT JOIN answers a ON a.token=p.token WHERE p.code=?
                  GROUP BY p.token ORDER BY p.name COLLATE NOCASE
                """,(code,))]
                for p in data["players"]:
                    p["wrong"]=p["total"]-p["correct"]
                    p["score"]=100*p["correct"]-50*p["wrong"]
                data["players"].sort(key=lambda p:(-p["score"],-p["correct"],p["name"].casefold()))
                data["answers"]=[dict(r) for r in c.execute("""
                  SELECT p.name, a.idx, a.question, a.choice, a.correct
                  FROM answers a JOIN players p ON p.token=a.token WHERE p.code=? ORDER BY p.name,a.idx
                """,(code,))] if data["phase"]=="finished" else []
            else:
                answers=[dict(r) for r in c.execute("SELECT * FROM answers WHERE token=? ORDER BY idx",(token,))]
                order=json.loads(room["sequence"]); idx=len(answers)
                streak=0
                for a in reversed(answers):
                    if not a["correct"]: break
                    streak+=1
                data.update(name=player["name"],idx=idx,question=order[idx] if idx<len(order) else None, streak=streak,
                            correct=sum(a["correct"] for a in answers),wrong=sum(1-a["correct"] for a in answers),
                            answers=answers if data["phase"]=="finished" else [],
                            last=answers[-1]["correct"] if answers else None)
            return data

    def answer(self, code, token, idx, choice):
        if choice not in SCALES: return False
        with self.db(True) as c:
            room=c.execute("SELECT r.* FROM rooms r JOIN players p ON p.code=r.code WHERE r.code=? AND p.token=?", (code,token)).fetchone()
            now=time.time()
            if not room or self.phase(room["start"],now)!="active": return False
            actual=c.execute("SELECT COUNT(*) FROM answers WHERE token=?",(token,)).fetchone()[0]
            order=json.loads(room["sequence"])
            if idx!=actual or actual>=len(order): return False
            qid=order[idx]
            c.execute("INSERT INTO answers VALUES(?,?,?,?,?,?)",(token,idx,qid,choice,int(choice==BANK[qid]["scale"]),now))
            return True
