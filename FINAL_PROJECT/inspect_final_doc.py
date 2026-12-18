from pathlib import Path
import sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

source=Path(r'C:\Users\USER\Documents\Codex\outputs\陳浚豪_CreditGuard-Agent_期末報告.docx')
doc=Document(source)
active=False
for i,element in enumerate(doc.element.body):
    if element.tag==qn('w:p'):
        p=Paragraph(element,doc)
        if p.style.name.startswith('Heading'):
            print(f'HEADING {i} {p.style.name}: {p.text}')
            if p.style.name=='Heading 1':active=p.text.startswith(('摘要','9.','11.','13.','附錄 B'))
        elif active and p.text:print(f'P {i}: {p.text}')
    elif active and element.tag==qn('w:tbl'):
        table=Table(element,doc)
        print('TABLE',i, [[c.text for c in row.cells] for row in table.rows])
print('GEOMETRY',[(s.page_width.inches,s.page_height.inches,s.left_margin.inches,s.right_margin.inches) for s in doc.sections])
