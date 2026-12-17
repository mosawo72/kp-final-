from pypdf import PdfReader
from pathlib import Path
for i,s in enumerate(['*160422107.pdf','*Thoriq (1).pdf']):
 d=PdfReader(next((Path.home()/'Downloads').glob(s)))
 print(len(d.pages),d.pages[0].mediabox)
 for j,p in enumerate(d.pages):
  if i or j<22 or j==23:Path(f'{i}-{j}.txt').write_text(p.extract_text(),encoding='utf8')
 for k,img in enumerate(d.pages[0].images):print(img.name,img.image.size);img.image.save(f'logo{i}{k}.png')
