import re, hashlib, sqlite3, json
from pathlib import Path
from decimal import Decimal, InvalidOperation
FIELDS=['vendor','invoice_id','date','currency','subtotal','tax','total']
def extract_text(path):
    import pytesseract
    from PIL import Image
    import fitz
    p=Path(path)
    if p.suffix.lower()=='.txt': return p.read_text(encoding='utf-8')
    if p.suffix.lower()=='.pdf':
        with fitz.open(p) as doc:
            return '\n'.join(page.get_text().strip() or pytesseract.image_to_string(Image.frombytes('RGB',(pix.width,pix.height),pix.samples)) for page in doc for pix in [page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)])
    with Image.open(p) as im: return pytesseract.image_to_string(im.convert('RGB'))
def parse(text):
    def match(pattern):
        m=re.search(pattern,text,re.I|re.M); return m.group(1).strip() if m else ''
    amount=r'\s*[:=]?\s*(?:USD|EUR|GBP|PKR|\$|€|£)?\s*([\d,]+(?:\.\d{2})?)\s*$'
    d={'vendor':match(r'^(?:vendor|supplier|merchant)\s*:\s*(.+)$') or next((s.strip() for s in text.splitlines() if s.strip()),''),'invoice_id':match(r'^(?:invoice|receipt)\s*(?:no\.?|number|id|#)\s*:?\s*([\w-]+)'), 'date':match(r'^(?:invoice\s+)?date\s*:\s*(.+)$'),'currency':match(r'\b(USD|EUR|GBP|PKR)\b') or ('$' in text and 'USD' or ''),'subtotal':match(r'^\s*sub\s*total'+amount),'tax':match(r'^\s*(?:tax|vat)'+amount),'total':match(r'^\s*(?:grand total|amount due|total)'+amount)}
    d['type']='Invoice' if re.search(r'\binvoice\b',text,re.I) else 'Receipt' if re.search(r'\breceipt\b',text,re.I) else 'Other'
    return d
def validate(d):
    issues=['Missing '+k for k in ('vendor','date','total','currency') if not d.get(k)]
    try:
        if all(d.get(k) for k in ('subtotal','tax','total')):
            a,b,c=[Decimal(d[k].replace(',','')) for k in ('subtotal','tax','total')]
            if abs(a+b-c)>Decimal('.01'): issues.append('Subtotal + tax does not equal total')
        if d.get('total') and Decimal(d['total'].replace(',',''))<0: issues.append('Negative total')
    except InvalidOperation: issues.append('Invalid amount')
    return issues
class Store:
    def __init__(self,path='extractiq.sqlite3'):
        self.db=sqlite3.connect(path); self.db.execute('CREATE TABLE IF NOT EXISTS docs (id INTEGER PRIMARY KEY, digest TEXT UNIQUE, name TEXT, raw TEXT, data TEXT, approved INTEGER DEFAULT 0)'); self.db.commit()
    def add(self,path):
        p=Path(path); digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if self.db.execute('SELECT 1 FROM docs WHERE digest=?',(digest,)).fetchone(): return False
        raw=extract_text(p); d=parse(raw); self.db.execute('INSERT INTO docs(digest,name,raw,data) VALUES(?,?,?,?)',(digest,p.name,raw,json.dumps(d))); self.db.commit(); return True
    def rows(self): return [(i,n,r,json.loads(d),bool(a)) for i,n,r,d,a in self.db.execute('SELECT id,name,raw,data,approved FROM docs ORDER BY id DESC')]
    def save(self,i,d,approved):
        self.db.execute('UPDATE docs SET data=?,approved=? WHERE id=?',(json.dumps(d),int(approved),i)); self.db.commit()
