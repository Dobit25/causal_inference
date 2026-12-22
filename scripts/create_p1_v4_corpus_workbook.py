"""Create authoring workbook from frozen drafts using Python stdlib only."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
TASKS=ROOT/'reports/annotation/semantic_stress_v1/public_tasks_DRAFT.jsonl'
PRIVATE=ROOT/'data/manifests/p1_v4_semantic_stress_authoring_private_inventory.jsonl'
TARGET=ROOT/'reports/annotation/semantic_stress_v1/corpus_working_v2.xlsx'
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'

def read_rows(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s]
def col(i):
    result=''
    while i:
        i,r=divmod(i-1,26);result=chr(65+r)+result
    return result
def cell(ref,value,style):
    # inlineStr prevents untrusted text from becoming an Excel formula.
    value=str(value)
    return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{escape(value)}</t></is></c>'
def sheet(rows,widths,freeze=True,filter_rows=True):
    views='<sheetViews><sheetView workbookViewId="0">'+('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>' if freeze else '')+'</sheetView></sheetViews>'
    cols='<cols>'+''.join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i,w in enumerate(widths,1))+'</cols>'
    body=[]
    for i,row in enumerate(rows,1):
        height=' ht="80" customHeight="1"' if i>1 and len(widths)>6 else ''
        body.append(f'<row r="{i}"{height}>'+''.join(cell(f'{col(j)}{i}',v,1 if i==1 else 2) for j,v in enumerate(row,1))+'</row>')
    filt=f'<autoFilter ref="A1:{col(len(rows[0]))}{len(rows)}"/>' if filter_rows else ''
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{NS}">{views}{cols}<sheetData>{"".join(body)}</sheetData>{filt}</worksheet>'

def build():
    tasks=read_rows(TASKS);private=read_rows(PRIVATE)
    byid={r['input_id']:r for r in private}
    assert len(tasks)==len(private)==len(byid)==240
    assert len({r['input_id'] for r in tasks})==240
    assert {r['input_id'] for r in tasks}==set(byid)
    work=[['input_id','scenario_id','rendering','pair_A','pair_B','original_text','edited_text','author_id','qa_id','qa_status','qa_notes']]
    management=[['input_id','scenario_id','rendering','design_stratum','domain','scaffold_index','seed','original_text_sha256','pair_A','pair_B']]
    for r in sorted(tasks,key=lambda x:x['input_id']):
        uid=r['input_id'];sid,rendering=uid.split('/');p=byid[uid];pair=r['requested_pair']
        assert hashlib.sha256(r['text'].encode('utf-8')).hexdigest().upper()==r['text_sha256']
        work.append([uid,sid,rendering,pair['A'],pair['B'],r['text'],'','','','',''])
        management.append([uid,sid,rendering,p['design_stratum'],p['domain'],p['scaffold_index'],p['seed'],r['text_sha256'],pair['A'],pair['B']])
    instructions=[['HUONG DAN — CHI BAN LAM VIEC, KHONG PHAI ANNOTATION FINAL'],
      ['1. Sheet Bien_tap: sua cot edited_text; giu nguyen ID, pair A/B va original_text.'],
      ['2. Moi scenario co hai rendering: dam bao cung y nghia, muc chac chan va evidence.'],
      ['3. Dien author_id, qa_id, qa_status va qa_notes; nguoi QA nen khac tac gia.'],
      ['4. Sheet Quan_tri_RIENG co design stratum/seed. KHONG gui workbook nay cho annotator.'],
      ['5. Khong nhap nhan gold hay model predictions vao workbook.'],
      ['6. Sau khi QA: freeze corpus FINAL, tao lai sentence IDs/offset/hash va xuat forms moi.'],
      ['7. File DRAFT hien tai khong duoc dung de annotation chinh thuc.'],
      ['8. Luu thanh ten moi va giu file goc; thong tin workbook nay chua phai gold freeze.'],
      ['Xem manual_annotation.md va reports/annotation/semantic_stress_v1/HANDOFF.md.']]
    content='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'+''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,4))+'</Types>'
    rels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    wb=f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="{NS}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Bien_tap" sheetId="1" r:id="rId1"/><sheet name="Quan_tri_RIENG" sheetId="2" r:id="rId2"/><sheet name="Huong_dan" sheetId="3" r:id="rId3"/></sheets></workbook>'
    wbrel='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,4))+'<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
    styles=f'''<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="{NS}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'''
    files={'[Content_Types].xml':content,'_rels/.rels':rels,'xl/workbook.xml':wb,'xl/_rels/workbook.xml.rels':wbrel,'xl/styles.xml':styles,
       'xl/worksheets/sheet1.xml':sheet(work,[36,17,23,24,24,75,75,18,18,18,50]),
       'xl/worksheets/sheet2.xml':sheet(management,[36,17,23,28,24,17,25,68,24,24]),
       'xl/worksheets/sheet3.xml':sheet(instructions,[110],False,False)}
    return files,work,management

def main():
    if TARGET.exists():raise SystemExit(f'Target already exists; refusing overwrite: {TARGET}')
    files,work,management=build()
    with ZipFile(TARGET,'x',compression=ZIP_DEFLATED) as z:
        for name,body in files.items():
            info=ZipInfo(name,(2026,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
            z.writestr(info,body.encode('utf-8'))
    print(json.dumps({'path':str(TARGET),'inputs':len(work)-1,'scenarios':len({r[1] for r in work[1:]}),
        'private_management_rows':len(management)-1,'sha256':hashlib.sha256(TARGET.read_bytes()).hexdigest().upper()},indent=2))
if __name__=='__main__':main()
