import docx,sqlite3
from reportlab.pdfgen.canvas import Canvas
from pathlib import Path
cases=['Barista, latte art, manual brew, espresso, customer service, kasir, hospitality. Pengalaman 2 tahun. Sertifikat SCA.','Kafe, pelayanan pelanggan, cashier, 1 tahun','BARISTA barista espresso','Kasir, hospitality, sertifikat','Kopi','Barista 3 tahun','F & B, manual brew','Coffee, latte art, espresso','Barista, kasir','Barista 1 tahun','Cafe, hospitality','Barista, manual brew, 2 tahun','Barista, sertifikasi','Belum pernah menjadi barista','Coffee, kasir']
with sqlite3.connect('recruitment.db') as db:
 db.execute('delete from applicants')
 db.execute("update settings set deadline='2026-12-31T23:59',is_closed=0")
for i,s in enumerate(cases,1):
 if i==2:
  d=docx.Document();d.add_table(1,1).cell(0,0).text=s;d.save('CV02.docx');continue
 c=Canvas('CV%02d.pdf'%i)
 c.setFont('Helvetica-Bold',18);c.drawString(50,760,'CV SIMULASI  /  Kandidat %02d'%i)
 c.setFont('Helvetica',12)
 import textwrap
 for j,line in enumerate(textwrap.wrap(s,70)):c.drawString(50,710-j*22,line)
 c.save()
Path('format.txt').write_text('barista')
