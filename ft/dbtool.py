"""Safe SQLite handling for the bots' trade databases.
snapshot SRC DST : consistent copy of a live database (sqlite backup API), safe while the bot writes.
restore SNAP LIVE: put the last good snapshot in place before the bot starts; falls back to LIVE if it is
                   healthy, otherwise starts fresh."""
import os, shutil, sqlite3, sys


def healthy(path):
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        ok = con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        con.close()
        return ok
    except Exception:
        return False


cmd, a, b = sys.argv[1:4]
if cmd == "snapshot":
    if os.path.exists(a):
        os.makedirs(os.path.dirname(b), exist_ok=True)
        tmp = b + ".tmp"
        src, dst = sqlite3.connect(a), sqlite3.connect(tmp)
        src.backup(dst)
        dst.close(); src.close()
        if healthy(tmp):
            os.replace(tmp, b)
            print("snapshot ok", b)
        else:
            os.remove(tmp)
            print("snapshot FAILED integrity, kept previous", b)
elif cmd == "restore":
    os.makedirs(os.path.dirname(b), exist_ok=True)
    for f in (b + "-wal", b + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    if os.path.exists(a) and healthy(a):
        shutil.copyfile(a, b)
        print("restored from snapshot", a)
    elif os.path.exists(b) and healthy(b):
        print("kept existing database", b)
    else:
        if os.path.exists(b):
            os.remove(b)
        print("no healthy database, starting fresh", b)
