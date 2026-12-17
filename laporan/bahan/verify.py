import sys,io,sqlite3,os
sys.path.append('lib')
import app
from pathlib import Path
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
import tempfile
with app.get_db() as db:
 rows=db.execute('select * from applicants order by id').fetchall()
 print([(r['full_name'],r['score']) for r in rows])
 assert [r['score'] for r in rows]==[97,22,23,0,0,15,10,20,20,25,5,45,30,15,5]
with tempfile.TemporaryDirectory(dir='.') as tmp:
 app.DATABASE=os.path.join(tmp,'isolated.db')
 app.app.config['UPLOAD_FOLDER']=tmp
 app.init_db()
 c=app.app.test_client()
 def send(n,file,data):
  return c.post('/',data=dict(full_name=n,contact='uji@example.org',cv_file=(io.BytesIO(data),file)),follow_redirects=True)
 assert b'wajib diisi' in send('  ','test.pdf',b'x').data
 assert b'Silakan pilih' in send('uji','',b'').data
 print('limit',send('uji','large.pdf',b'x'*(16*1024**2)).status_code)
 im=Image.new('RGB',(480,120),'white')
 from PIL import ImageDraw,ImageFont
 ImageDraw.Draw(im).text((10,10),'Barista',fill='black',font=ImageFont.truetype('arial.ttf',38))
 buf=io.BytesIO();im.save(buf,format='PDF')
 for n,data in [('scan',buf.getvalue()),('rusak',b'broken')]:
  assert b'berhasil dikirim' in send(n,n+'.pdf',data).data
 with app.get_db() as db:
  print([tuple(r) for r in db.execute('select full_name,score,matched_keywords from applicants')])
  db.execute('update settings set is_closed=1')
 assert b'tidak dapat diproses' in send('uji','test.pdf',b'x').data
 with app.get_db() as db:assert db.execute('select count(*) from applicants').fetchone()[0]==2
 db.close();import gc;gc.collect()
print('checks OK')
for n in 'form1 form2 closed late stop open expired bad empty res0 deny again logout full after'.split():
 im=Image.open(n+'.png');im.thumbnail((300,950));im.save('m'+n+'.png')

