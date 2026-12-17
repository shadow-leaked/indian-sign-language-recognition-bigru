import hashlib,hmac,secrets,time
import numpy as np
class Review:
    def __init__(self,db):
        self.db=db; self.until=0
        db.execute('CREATE TABLE IF NOT EXISTS admin_auth (id INTEGER PRIMARY KEY, salt BLOB,digest BLOB,failures INTEGER DEFAULT 0,blocked REAL DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS reviews (capture_id TEXT PRIMARY KEY,state TEXT)'); db.commit()
    def configured(self): return self.db.execute('SELECT 1 FROM admin_auth').fetchone() is not None
    def active(self): return time.monotonic()<self.until
    def login(self,pin):
        if not(pin.isascii() and pin.isdigit() and 8<=len(pin)<=32): return 'Use 8–32 digits.'
        row=self.db.execute('SELECT salt,digest,failures,blocked FROM admin_auth WHERE id=1').fetchone()
        salt=row[0] if row else secrets.token_bytes(16)
        if row and time.time()<row[3]: return 'Wait five minutes.'
        digest=hashlib.scrypt(pin.encode(),salt=salt,n=16384,r=8,p=1)
        with self.db:
            if not row: self.db.execute('INSERT INTO admin_auth(id,salt,digest) VALUES(1,?,?)',(salt,digest))
            elif not hmac.compare_digest(digest,row[1]):
                n=row[2]+1; self.db.execute('UPDATE admin_auth SET failures=?,blocked=? WHERE id=1',(n,time.time()+300 if n>=5 else 0)); return 'Incorrect PIN.'
            else: self.db.execute('UPDATE admin_auth SET failures=0,blocked=0 WHERE id=1')
        self.until=time.monotonic()+600; return 'Administrator unlocked for ten minutes.'
    def rows(self):
        if not self.active(): return []
        return [dict(id=i,label=l,corrected=c,score=s,state=r) for i,l,c,s,r in self.db.execute("SELECT c.id,c.label,c.corrected,c.score,COALESCE(r.state,'pending') FROM captures c LEFT JOIN reviews r ON c.id=r.capture_id ORDER BY c.created DESC LIMIT 200")]
    def decide(self,ident,state,labels):
        if not self.active(): return 'Unlock administrator access first.'
        if state not in ('approved','rejected','withdrawn'): return 'Invalid action.'
        row=self.db.execute('SELECT corrected,landmarks FROM captures WHERE id=?',(ident,)).fetchone()
        if row is None: return 'Sample not found.'
        if state=='approved':
            label,blob=row
            if label not in labels or not blob or len(blob)!=32*141*4: return 'Invalid sample.'
            x=np.frombuffer(blob,dtype='<f4').reshape(32,141)
            if not np.isfinite(x).all() or not np.isin(x[:,138:], [0,1]).all() or np.maximum(x[:,138],x[:,139]).mean()<.25: return 'Insufficient landmark quality.'
            if self.db.execute("SELECT 1 FROM captures c JOIN reviews r ON c.id=r.capture_id WHERE c.id<>? AND c.landmarks=? AND r.state='approved'",(ident,blob)).fetchone(): return 'Duplicate approved sample.'
        with self.db:
            if state=='withdrawn':
                self.db.execute('DELETE FROM reviews WHERE capture_id=?',(ident,)); self.db.execute('DELETE FROM captures WHERE id=?',(ident,))
            else: self.db.execute('INSERT OR REPLACE INTO reviews VALUES(?,?)',(ident,state))
        return 'Sample '+state+'.'
