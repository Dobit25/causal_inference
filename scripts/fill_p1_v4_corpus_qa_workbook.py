"""Record user-specified QA fields in a NEW workbook; preserve source."""
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'reports/annotation/semantic_stress_v1/corpus_working_v2_authored_v2.xlsx'
TARGET=SOURCE.with_name('corpus_working_v2_authored_v2_qa.xlsx')
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def cells(body):
    tree=E.fromstring(body)
    return {c.attrib['r']:E.tostring(c) for c in tree.findall('.//s:sheetData/s:row/s:c',NS)}

def main():
    if TARGET.exists():raise RuntimeError('refusing to overwrite existing QA workbook')
    source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with ZipFile(SOURCE) as source:
        old=source.read('xl/worksheets/sheet1.xml')
        text=old.decode('utf-8')
        expected={f'{col}{i}':value for i in range(2,242) for col,value in [('I','qa_1'),('J','PASS')]}
        for ref,value in expected.items():
            pattern=rf'<c\b(?=[^>]*\br="{ref}")[^>]*?(?:/>|>.*?</c>)'
            matches=list(re.finditer(pattern,text,re.S))
            if len(matches)!=1:raise RuntimeError('missing/duplicate cell '+ref)
            original=matches[0].group()
            style=re.search(r'\bs="([^"]*)"',original)
            style_attr=f' s="{style.group(1)}"' if style else ''
            replacement=f'<c r="{ref}"{style_attr} t="inlineStr"><is><t>{value}</t></is></c>'
            text=text[:matches[0].start()]+replacement+text[matches[0].end():]
        new=text.encode('utf-8');before,after=cells(old),cells(new)
        assert set(before)==set(after)
        changed={k for k in before if before[k]!=after[k]}
        assert changed==set(expected)
        with ZipFile(TARGET,'x') as output:
            for info in source.infolist():
                output.writestr(info,new if info.filename=='xl/worksheets/sheet1.xml' else source.read(info.filename))
    with ZipFile(SOURCE) as source,ZipFile(TARGET) as output:
        assert output.testzip() is None
        for name in source.namelist():
            if name!='xl/worksheets/sheet1.xml':assert source.read(name)==output.read(name)
        tree=E.fromstring(output.read('xl/worksheets/sheet1.xml'))
        got={c.attrib['r']:''.join(c.itertext()) for c in tree.findall('.//s:c',NS)}
        assert all(got[ref]==value for ref,value in expected.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
    print('PASS: 240 rows; qa_id=qa_1; qa_status=PASS; only 480 QA cells changed; source preserved')
    print(TARGET)

if __name__=='__main__':main()
