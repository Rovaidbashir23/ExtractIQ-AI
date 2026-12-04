import sys,json,csv
from pathlib import Path
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QListWidget,QPlainTextEdit,QFormLayout,QLineEdit,QFileDialog,QMessageBox,QSplitter)
from PySide6.QtCore import Qt,QThread,Signal
from engine import Store,FIELDS,validate
class Importer(QThread):
    finished_batch=Signal(str)
    def __init__(self,paths): super().__init__(); self.paths=paths
    def run(self):
        store=Store(); messages=[]
        for p in self.paths:
            try: messages.append(Path(p).name+(': imported' if store.add(p) else ': duplicate skipped'))
            except Exception as e: messages.append(Path(p).name+': '+str(e))
        store.db.close(); self.finished_batch.emit('\n'.join(messages))
class App(QMainWindow):
    def __init__(self):
        super().__init__(); self.store=Store(); self.current=None; self.setWindowTitle('ExtractIQ AI | Document Automation Studio'); self.resize(1200,760)
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root)
        title=QLabel('ExtractIQ AI'); title.setObjectName('title'); layout.addWidget(title); layout.addWidget(QLabel('DOCUMENT AUTOMATION STUDIO  /  LOCAL PROCESSING'))
        self.stats=QLabel(); layout.addWidget(self.stats); bar=QHBoxLayout(); layout.addLayout(bar)
        self.imp=QPushButton('Import batch'); self.imp.clicked.connect(self.import_docs); bar.addWidget(self.imp)
        for label,fn in [('Save review',lambda:self.save(False)),('Approve',lambda:self.save(True)),('Export approved',self.export)]:
            b=QPushButton(label); b.clicked.connect(fn); bar.addWidget(b)
        split=QSplitter(); layout.addWidget(split,1); self.list=QListWidget(); split.addWidget(self.list); self.raw=QPlainTextEdit(); self.raw.setReadOnly(True); split.addWidget(self.raw)
        panel=QWidget(); form=QFormLayout(panel); self.fields={}
        for k in ['type']+FIELDS:
            e=QLineEdit(); self.fields[k]=e; form.addRow(k.replace('_',' ').title(),e)
        self.status=QLabel(); self.status.setWordWrap(True); form.addRow(self.status); split.addWidget(panel); split.setSizes([240,480,400]); self.list.currentRowChanged.connect(self.select); self.refresh()
    def refresh(self):
        self.current=None; self.records=self.store.rows(); self.list.clear()
        for i,n,r,d,a in self.records: self.list.addItem(('✓ ' if a else '○ ')+n)
        approved=sum(a for _,_,_,_,a in self.records); self.stats.setText(f'{len(self.records)} documents   |   {approved} approved   |   {len(self.records)-approved} awaiting review')
        if self.records:self.list.setCurrentRow(0)
    def select(self,row):
        if row<0:return
        self.current,n,raw,d,a=self.records[row]; self.raw.setPlainText(raw)
        for k,e in self.fields.items():e.setText(d.get(k,''))
        self.status.setText(('Approved. ' if a else 'Review required. ')+('; '.join(validate(d)) or 'No rule violations detected. Verify against source.'))
    def import_docs(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Import documents','','Documents (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.txt)')
        if paths:
            self.imp.setEnabled(False); self.worker=Importer(paths); self.worker.finished_batch.connect(self.import_done); self.worker.start()
    def import_done(self,msg): self.imp.setEnabled(True); self.refresh(); QMessageBox.information(self,'Import results',msg)
    def save(self,approve):
        if self.current is None:return
        d={k:e.text().strip() for k,e in self.fields.items()}; issues=validate(d)
        if approve and issues: QMessageBox.warning(self,'Review needed','\n'.join(issues)); return
        self.store.save(self.current,d,approve); self.refresh()
    def export(self):
        rows=[{'filename':n,**d} for _,n,_,d,a in self.store.rows() if a]
        if not rows: QMessageBox.information(self,'Export','Approve documents first.'); return
        p,_=QFileDialog.getSaveFileName(self,'Export approved','extractiq.csv','CSV (*.csv);;JSON (*.json);;Excel (*.xlsx)')
        if not p:return
        try:
            if p.endswith('.json'):Path(p).write_text(json.dumps(rows,indent=2),encoding='utf-8')
            elif p.endswith('.xlsx'):
                from openpyxl import Workbook
                w=Workbook(); s=w.active; s.append(list(rows[0]));
                for row in rows:s.append([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in row.values()])
                w.save(p)
            else:
                with open(p,'w',newline='',encoding='utf-8') as f:
                    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()} for row in rows)
            QMessageBox.information(self,'Export','Export complete')
        except Exception as e: QMessageBox.warning(self,'Export failed',str(e))
if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyleSheet('QWidget{background:#111827;color:#e5e7eb;font-size:14px} QLabel#title{font-size:32px;font-weight:bold;color:#a5b4fc} QPushButton{background:#4338ca;padding:10px;border-radius:6px} QLineEdit,QPlainTextEdit,QListWidget{background:#1f2937;border:1px solid #374151;padding:8px}'); win=App();win.show();sys.exit(app.exec())
