from __future__ import annotations
import os, re, uuid, sqlite3, html, io, hmac
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pypdf import PdfReader
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

ROOT=Path(__file__).resolve().parent
DATA=Path(os.getenv('SRHR_DATA_DIR',ROOT/'private_data')).resolve()
REPORTS=DATA/'reports'; UPLOADS=DATA/'uploads'; DB=DATA/'research.sqlite3'
MAX_BYTES=20*1024*1024
ALLOWED={'.pdf','.docx','.txt'}
COUNTIES=['Baringo','Bomet','Bungoma','Busia','Elgeyo-Marakwet','Embu','Garissa','Homa Bay','Isiolo','Kajiado','Kakamega','Kericho','Kiambu','Kilifi','Kirinyaga','Kisii','Kisumu','Kitui','Kwale','Laikipia','Lamu','Machakos','Makueni','Mandera','Marsabit','Meru','Migori','Mombasa','Murang’a','Nairobi','Nakuru','Nandi','Narok','Nyamira','Nyandarua','Nyeri','Samburu','Siaya','Taita-Taveta','Tana River','Tharaka-Nithi','Trans Nzoia','Turkana','Uasin Gishu','Vihiga','Wajir','West Pokot']
THEMES={'Family planning':['family planning','contraceptive','fp commodities','birth spacing'],'Reproductive health':['reproductive health','srhr','sexual and reproductive'],'Maternal health':['maternal','antenatal','postnatal','midwife'],'SRHR financing':['budget allocation','expenditure','financing','budget analysis'],'Health workforce':['health worker','human resources for health','staffing'],'Commodities and supply chain':['stock-out','commodity','supply chain','availability']}
app=FastAPI(title='SRHR Research Intelligence API',version='1.0.0')
origins=[x.strip() for x in os.getenv('SRHR_ALLOWED_ORIGINS','').split(',') if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins or ['http://localhost:8000'],allow_credentials=False,allow_methods=['GET','POST'],allow_headers=['Content-Type','Authorization'])

def init():
    for p in (REPORTS,UPLOADS):p.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(DB) as c:c.execute('''CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,title TEXT,county TEXT,theme TEXT,filename TEXT,created_at TEXT,report_path TEXT,pdf_path TEXT,word_count INTEGER,source_hash TEXT)''')
init()
def guard(token:Optional[str]):
    expected=os.getenv('SRHR_API_TOKEN','').strip()
    if not expected:
        raise HTTPException(503,'Research API is not configured for authenticated access.')
    if not hmac.compare_digest(token or '', f'Bearer {expected}'):
        raise HTTPException(401,'Authentication required')
def extract(path:Path)->str:
    ext=path.suffix.lower()
    try:
        if ext=='.pdf':
            reader=PdfReader(str(path))
            if reader.is_encrypted:raise HTTPException(422,'Password-protected PDFs are not supported. Upload an accessible PDF.')
            return '\\n'.join((p.extract_text() or '') for p in reader.pages)
        if ext=='.docx':return '\\n'.join(p.text for p in Document(path).paragraphs)
        return path.read_text(encoding='utf-8',errors='replace')
    except HTTPException:raise
    except Exception as e:raise HTTPException(422,f'Could not read document: {e}')
def classify(text:str,selected:str):
    lower=text.lower();county=selected if selected not in ('Auto-detect','Other / not specified') else next((c for c in COUNTIES if re.search(r'\b'+re.escape(c.lower())+r'\b',lower)), 'Not specified')
    if selected=='All counties / National':county='National / multi-county'
    theme=selected if selected!='Auto-classify' else max(THEMES,key=lambda k:sum(lower.count(w) for w in THEMES[k]))
    scores={k:sum(lower.count(w) for w in words) for k,words in THEMES.items()}
    if selected=='Auto-classify' and max(scores.values(),default=0)==0:theme='General SRHR research'
    return county,theme,scores
def make_html(rid,title,county,theme,text,filename,scores):
    words=re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*",text); count=len(words)
    excerpts=[]
    for sentence in re.split(r'(?<=[.!?])\\s+',text):
        if any(term in sentence.lower() for term in ['budget','family planning','contracept','maternal','stock-out','reproductive health','expenditure']):
            s=' '.join(sentence.split())
            if 45<len(s)<450 and s not in excerpts:excerpts.append(s)
        if len(excerpts)>=8:break
    findings=''.join(f'<li>{html.escape(s)}</li>' for s in excerpts) or '<li>No keyword-rich passages were detected. Review the source document manually.</li>'
    score_rows=''.join(f'<tr><td>{html.escape(k)}</td><td>{v}</td></tr>' for k,v in sorted(scores.items(),key=lambda x:-x[1]))
    safe_title=html.escape(title);stamp=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{safe_title} | SRHR Evidence Brief</title><style>body{{font:16px/1.65 Arial,sans-serif;color:#1d3028;margin:0;background:#f4f7f4}}main{{max-width:900px;margin:36px auto;background:white;padding:42px;box-shadow:0 8px 30px #153b2412}}header{{border-bottom:3px solid #236b49;padding-bottom:20px}}h1{{font-size:30px;line-height:1.2}}h2{{margin-top:30px;color:#236b49}}.meta{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.meta div{{background:#f1f6f2;padding:12px}}small{{color:#6a7c70}}table{{width:100%;border-collapse:collapse}}td,th{{padding:9px;border-bottom:1px solid #e4ebe5;text-align:left}}.note{{background:#fff8e8;padding:14px;border-left:4px solid #d2ae6a}}footer{{margin-top:40px;border-top:1px solid #ddd;padding-top:15px;color:#66766c;font-size:12px}}@media print{{body{{background:white}}main{{margin:0;box-shadow:none;padding:10px}}}}</style></head><body><main><header><small>FIELDINSIGHT · SRHR DATA & RESOURCE INTELLIGENCE</small><h1>{safe_title}</h1><p>County evidence brief · Automatically generated document analysis</p></header><section class="meta"><div><small>COUNTY</small><br><b>{html.escape(county)}</b></div><div><small>RESEARCH THEME</small><br><b>{html.escape(theme)}</b></div><div><small>DOCUMENT</small><br><b>{html.escape(filename)}</b></div></section><h2>Executive overview</h2><p>This brief indexes an uploaded document for research discovery. It contains automated metadata classification and text-based indicators; it is not a validated policy conclusion or funding recommendation.</p><p><b>Extracted words:</b> {count:,}. <b>Generated:</b> {stamp}.</p><h2>Theme indicators</h2><table><tr><th>Topic</th><th>Keyword matches</th></tr>{score_rows}</table><h2>Relevant passages for researcher review</h2><ul>{findings}</ul><div class="note"><b>Research integrity notice</b><br>Automated extraction can miss scanned images, tables, context, negation and local terminology. Verify all findings against the source PDF and conduct human review before citing or making funding decisions. No sensitive respondent-level data should be published.</div><footer>Report ID: {rid}<br>Generated by FieldInsight SRHR Research Intelligence. Source document is not publicly exposed by this report link.</footer></main></body></html>'''
def make_pdf(path,title,county,theme,filename,text,scores,rid):
    styles=getSampleStyleSheet();story=[Paragraph('FIELDINSIGHT · SRHR EVIDENCE BRIEF',styles['Kicker'] if 'Kicker' in styles else styles['Normal']),Spacer(1,12),Paragraph(html.escape(title),styles['Title']),Paragraph(f'County: {html.escape(county)} | Theme: {html.escape(theme)}',styles['Normal']),Spacer(1,18),Paragraph('Automated document analysis. Not a validated policy conclusion or funding recommendation.',styles['Italic']),Spacer(1,14),Paragraph('Theme indicators',styles['Heading2'])]
    for k,v in sorted(scores.items(),key=lambda x:-x[1]):story.append(Paragraph(f'{html.escape(k)}: {v} keyword matches',styles['BodyText']))
    story += [Spacer(1,12),Paragraph('Document summary',styles['Heading2']),Paragraph(f'Source file: {html.escape(filename)}. Extracted words: {len(text.split())}.',styles['BodyText']),Spacer(1,10),Paragraph('Human review required: verify all findings against the original document, especially scanned pages, tables, local context and respondent confidentiality.',styles['BodyText']),Spacer(1,12),Paragraph(f'Report ID: {rid}',styles['Normal'])]
    SimpleDocTemplate(str(path),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=50,bottomMargin=50,title=title,author='FieldInsight').build(story)
@app.get('/health')
def health():return {'status':'ok','service':'SRHR Research Intelligence','version':'1.0.0'}
@app.post('/api/analyse')
async def analyse(file:UploadFile=File(...),county:str=Form('Auto-detect'),theme:str=Form('Auto-classify'),authorization:Optional[str]=Header(None)):
    guard(authorization);ext=Path(file.filename or '').suffix.lower()
    if ext not in ALLOWED:raise HTTPException(415,'Upload PDF, DOCX or TXT only')
    raw=await file.read(MAX_BYTES+1)
    if not raw or len(raw)>MAX_BYTES:raise HTTPException(413,'File is empty or exceeds 20 MB')
    rid=uuid.uuid4().hex;stored=UPLOADS/f'{rid}{ext}';stored.write_bytes(raw)
    text=extract(stored)
    if len(text.strip())<80:stored.unlink(missing_ok=True);raise HTTPException(422,'No usable text found. OCR the scanned PDF first, then upload a searchable PDF.')
    county,theme,scores=classify(text,theme);title=Path(file.filename).stem.replace('_',' ').replace('-',' ').strip() or 'SRHR Research Document'
    report=make_html(rid,title,county,theme,text,Path(file.filename).name,scores);hp=REPORTS/f'{rid}.html';pp=REPORTS/f'{rid}.pdf';hp.write_text(report,encoding='utf-8');make_pdf(pp,title,county,theme,Path(file.filename).name,text,scores,rid)
    import hashlib
    with sqlite3.connect(DB) as c:c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?,?,?,?,?)',(rid,title,county,theme,Path(file.filename).name,datetime.now(timezone.utc).isoformat(),str(hp),str(pp),len(text.split()),hashlib.sha256(raw).hexdigest()))
    base=os.getenv('PUBLIC_API_URL','').rstrip('/')
    return {'id':rid,'title':title,'county':county,'theme':theme,'pages':len(PdfReader(str(stored)).pages) if ext=='.pdf' else None,'report_url':f'{base}/reports/{rid}' if base else f'/reports/{rid}','html_url':f'{base}/reports/{rid}' if base else f'/reports/{rid}','pdf_url':f'{base}/reports/{rid}/pdf' if base else f'/reports/{rid}/pdf'}
@app.get('/api/reports')
def county_reports(county:str,authorization:Optional[str]=Header(None)):
    guard(authorization)
    with sqlite3.connect(DB) as c:rows=c.execute('SELECT id,title,county,theme,created_at FROM reports WHERE county=? OR ? IN (\'All 47 counties\',\'National / multi-county\') ORDER BY created_at DESC LIMIT 100',(county,county)).fetchall()
    if not rows:raise HTTPException(404,'No indexed documents for this county yet. Upload a report first.')
    rid=rows[0][0];base=os.getenv('PUBLIC_API_URL','').rstrip('/');return {'county':county,'count':len(rows),'html_url':f'{base}/reports/{rid}' if base else f'/reports/{rid}','pdf_url':f'{base}/reports/{rid}/pdf' if base else f'/reports/{rid}/pdf','documents':[{'id':r[0],'title':r[1],'county':r[2],'theme':r[3],'created_at':r[4]} for r in rows]}
@app.get('/reports/{rid}',response_class=HTMLResponse)
def report(rid:str,authorization:Optional[str]=Header(None)):
    guard(authorization)
    if not re.fullmatch(r'[a-f0-9]{32}',rid):raise HTTPException(404,'Report not found')
    p=REPORTS/f'{rid}.html'
    if not p.exists():raise HTTPException(404,'Report not found')
    return HTMLResponse(p.read_text(encoding='utf-8'))
@app.get('/reports/{rid}/pdf')
def report_pdf(rid:str,authorization:Optional[str]=Header(None)):
    guard(authorization)
    if not re.fullmatch(r'[a-f0-9]{32}',rid):raise HTTPException(404,'Report not found')
    p=REPORTS/f'{rid}.pdf'
    if not p.exists():raise HTTPException(404,'Report not found')
    return FileResponse(p,media_type='application/pdf',filename=f'srhr-evidence-{rid[:8]}.pdf')
