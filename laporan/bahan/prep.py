from PIL import Image,ImageFont,ImageDraw
import pypdfium2 as pdf
for row in """login 340 100 660 1000
dash 0 0 1624 900
portal 195 140 1230 1480
deny bad again logout 410 130 810 850
empty res0 res1 res2 0 0 1624 250
form1 form2 215 650 1190 1045
rank closed open expired 0 0 1624 885
stop late 190 500 1240 630
full 38 755 1548 850
after 38 900 1548 820
cut 38 2115 1548 550
zero 38 2895 1548 360
middle 38 1680 1548 845
ctrl 30 435 1564 440""".splitlines():
 *ns,x,y,w,h=row.split();x,y,w,h=map(int,(x,y,w,h))
 for n in ns:
  src='after' if n in ['cut','zero','middle','ctrl'] else n
  a=Image.open(src+'.png')
  if n=='login':x,w=425,780
  a.crop((x,y,x+w,min(y+h,a.height))).save('pic'+n+'.png')
  a=Image.open('pic'+n+'.png');a.thumbnail((320,380));a.save('t'+n+'.png')
a=pdf.PdfDocument('CV01.pdf')[0].render(scale=2).to_pil();a.crop((65,95,1120,350)).save('piccv.png')
def chart(name,rows):
 im=Image.new('RGB',(1600,220*len(rows)-50),'white');d=ImageDraw.Draw(im)
 for i,line in enumerate(rows):
  y=i*220
  for j,s in enumerate(line):
   w=1600//len(line);x=j*w
   d.rounded_rectangle((x+14,y+4,x+w-14,y+164),16,fill=('#e9eef1' if i%2 else '#fafafa'),outline='#263744',width=4)
   for k,t in enumerate(s.split('|')):
    d.text((x+w/2,y+54+60*k),t,font=ImageFont.truetype('timesbd.ttf' if k==0 else 'times.ttf',43 if k==0 else 38),anchor='mm',fill='#152633')
  if i:
   d.line((800,y-55,800,y-7),fill='black',width=5);d.polygon([(785,y-17),(815,y-17),(800,y+3)],fill='black')
 im.save('pic'+name+'.png')
chart('arch',[['Pelamar dan administrator|Peramban web'],['Flask • app.py|Rute, validasi formulir, sesi dan tampilan Jinja'],['sorter.py|Ekstraksi teks dan pemberian skor'],['Penyimpanan hasil|SQLite untuk data pelamar dan direktori uploads untuk berkas']])
chart('flow',[['Penerimaan lamaran|Periksa status portal, identitas dan ekstensi berkas'],['Berkas yang diterima|Simpan CV dan baca teks PDF atau DOCX'],['Pemeriksaan istilah dasar|Adakah istilah yang sesuai dengan bidang usaha?'],['Tidak ada atau teks kosong|Skor 0, tanpa rincian','Ada|Jumlahkan bobot dan bonus'],['Penyajian hasil|Simpan skor dan urutkan saat dasbor dibuka']])
chart('db',[['settings|id (PK), deadline, is_closed','applicants|id (PK), full_name, contact, filename'],['Pembacaan oleh aplikasi|Status portal dari settings dan hasil penilaian dari applicants']])

