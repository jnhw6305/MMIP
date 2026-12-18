"""Annotate existing embedded chart workbooks without changing chart ranges."""
import io
import json
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

root = Path(__file__).resolve().parent
sources = json.loads((root / 'chart_sources.json').read_text(encoding='utf-8'))
with zipfile.ZipFile(root / 'candidate.pptx') as original:
    with zipfile.ZipFile(root / 'candidate-with-sources.pptx', 'w', zipfile.ZIP_DEFLATED) as out:
        workbooks = [n for n in original.namelist() if '/embeddings/' in n and n.endswith('.xlsx')]
        assert len(workbooks) == 4
        for member in original.infolist():
            data = original.read(member.filename)
            if member.filename in workbooks:
                index = workbooks.index(member.filename)
                book = load_workbook(io.BytesIO(data))
                sheet = book.active
                if sheet['A1'].value is None:
                    sheet['A1'] = '類別'
                end = sheet.max_row + 2
                sheet.cell(end, 1, 'Source')
                sheet.cell(end, 2, sources[index])
                sheet.column_dimensions['A'].width = 24
                sheet.column_dimensions['B'].width = 75
                sheet.row_dimensions[end].height = 70
                for row in sheet:
                    for cell in row:
                        if cell.value is not None:
                            cell.font = Font(name='Microsoft JhengHei', size=11, bold=cell.row == 1)
                            cell.alignment = Alignment(vertical='top', wrap_text=True)
                buffer = io.BytesIO(); book.save(buffer)
                # Retain the exact numeric XML literals exported with the chart.
                # openpyxl otherwise serializes some source doubles to 15 digits.
                ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                patched = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(data)) as before, zipfile.ZipFile(buffer) as after:
                    with zipfile.ZipFile(patched, 'w', zipfile.ZIP_DEFLATED) as target:
                        for entry in after.infolist():
                            body = after.read(entry.filename)
                            if entry.filename.startswith('xl/worksheets/') and entry.filename.endswith('.xml') and entry.filename in before.namelist():
                                old = ET.fromstring(before.read(entry.filename)); new = ET.fromstring(body)
                                literals = {cell.attrib['r']: cell.find('s:v', ns).text for cell in old.findall('.//s:c', ns)
                                            if cell.get('t') in (None, 'n') and cell.find('s:v', ns) is not None}
                                for cell in new.findall('.//s:c', ns):
                                    if cell.get('r') in literals and cell.find('s:v', ns) is not None:
                                        cell.find('s:v', ns).text = literals[cell.get('r')]
                                body = ET.tostring(new, encoding='utf-8', xml_declaration=True)
                            target.writestr(entry, body)
                data = patched.getvalue()
            out.writestr(member, data)
print('Annotated four existing chart workbooks; values and chart ranges retained.')
