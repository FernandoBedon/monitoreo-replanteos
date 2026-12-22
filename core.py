"""Data preparation and local snapshot history. No UI dependencies."""
from __future__ import annotations
import io, json, re, sqlite3, unicodedata, hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd

STATES = ['Actualizado', 'Desestimado', 'En ejecución de obra', 'En proceso', 'No hay PRP', 'Observado', 'Planos identificados', 'Pendiente', 'Sin clasificar']
COLORS = dict(zip(STATES, ['#16a36c','#64748b','#2563eb','#0e9fbd','#8b5cf6','#e5a12a','#db2777','#e05b60','#8292a5']))
ALIASES = {
    'Actualizado': {'actualizado','actualizada','actualizados','actualizadas','cerrado','cerrada','completado','completada','finalizado','finalizada','atendido','atendida'},
    'Observado': {'observado','observada','observados','observadas','con observaciones','observacion'},
    'Desestimado': {'desestimado','desestimada','desestimados','desestimadas'},
    'En ejecución de obra': {'en ejecucion de obra','en ejecucion de obras'},
    'En proceso': {'en proceso'},
    'No hay PRP': {'no hay prp'},
    'Planos identificados': {'planos identificados','plano identificado'},
    'Pendiente': {'pendiente','pendientes','por actualizar','por atender','en revision','sin iniciar'},
}

def norm(x):
    if pd.isna(x): return ''
    if isinstance(x, float) and x.is_integer(): x = int(x)
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',str(x)) if not unicodedata.combining(c)).strip().lower().split())

def celltext(x):
    if pd.isna(x): return ''
    if isinstance(x,float) and x.is_integer(): return str(int(x))
    return str(x).strip()

def codes(x):
    parts = re.split(r'[,;\n\r]+', celltext(x))
    out = set()
    for p in parts:
        p = norm(p).upper()
        p = re.sub(r'[‐‑‒–—−]', '-', p)
        p = re.sub(r'\s*-\s*','-',p)
        # Standardize prefix followed by digits, without merging different prefixes.
        p = re.sub(r'^(ODM|LCL|OT)\s+(\d+)$',r'\1-\2',p)
        if p and p not in {'-','N/A','NA','NAN','NONE','SIN ODM','S/D'}: out.add(p)
    return tuple(sorted(out))

def status_label(x):
    return norm(x) or '(vacio)'

def suggested(label):
    for s, vals in ALIASES.items():
        if label in vals: return s
    return STATES[-1]

def datecol(s):
    def one(x):
        if pd.isna(x) or celltext(x)=='': return pd.NaT
        try:
            if isinstance(x,(int,float)) and not isinstance(x,bool):
                # Excel serial dates, not integer YYYYMMDD or arbitrary identifiers.
                if 20000 <= x <= 80000: return pd.Timestamp('1899-12-30')+pd.to_timedelta(x,unit='D')
                return pd.NaT
            v = celltext(x)
            if re.match(r'^\d{4}-\d{2}-\d{2}',v): t=pd.to_datetime(v,errors='coerce',yearfirst=True)
            else: t=pd.to_datetime(x,dayfirst=True,errors='coerce')
            if pd.isna(t): return pd.NaT
            if getattr(t,'tzinfo',None) is not None: t=t.tz_localize(None)
            return t
        except (ValueError,TypeError,OverflowError): return pd.NaT
    return pd.to_datetime(s.map(one),errors='coerce')

def prepare(raw, key, state, entry=None, updated=None, dimensions=None, mapping=None, dedup='latest'):
    dimensions=dimensions or []; mapping=mapping or {}
    df=pd.DataFrame(index=raw.index)
    df['ODM original']=raw[key].map(celltext)
    df['Órdenes']=raw[key].map(codes)
    df['Caso']=df['Órdenes'].map(lambda x: ', '.join(x))
    df['Estado original']=raw[state].map(celltext)
    df['Estado']=raw[state].map(status_label).map(mapping).fillna(STATES[-1])
    df['Ingreso']=datecol(raw[entry]) if entry else pd.NaT
    df['Actualización']=datecol(raw[updated]) if updated else pd.NaT
    for i,c in enumerate(dimensions): df[f'Dim {i+1}']=raw[c].map(celltext).replace('','(Sin dato)')
    df['_row']=range(len(df))
    invalid=int(df['Caso'].eq('').sum())
    invalid_dates={}
    for label,c in [('Ingreso',entry),('Actualización',updated)]:
        if c: invalid_dates[label]=int((raw[c].map(celltext).ne('') & df[label].isna()).sum())
    valid=df[df['Caso'].ne('')].copy()
    groups=valid.groupby('Caso',sort=False)
    dup_rows=int(valid['Caso'].duplicated().sum())
    conflicts=groups['Estado'].nunique(); conflict_keys=set(conflicts[conflicts>1].index)
    duplicate_report=valid[valid['Caso'].duplicated(keep=False)].copy()
    duplicate_report['Conflicto de estado']=duplicate_report['Caso'].isin(conflict_keys)
    if dedup=='latest': valid=valid.sort_values(['Actualización','_row'],ascending=[False,True],na_position='last',kind='stable')
    valid=valid.drop_duplicates('Caso',keep='first').sort_values('_row').reset_index(drop=True)
    valid['Cantidad de órdenes']=valid['Órdenes'].map(len)
    valid['Conflicto de estado']=valid['Caso'].isin(conflict_keys)
    return valid, {'filas':len(raw),'sin_odm':invalid,'duplicados':dup_rows,'conflictos':len(conflict_keys),'fechas_invalidas':invalid_dates}, duplicate_report

def unique_orders(df):
    return len({c for row in df['Órdenes'] for c in row})

def count_states(df):
    return df['Estado'].value_counts().reindex(STATES,fill_value=0).astype(int)

def monthly(df,datefield):
    z=df.dropna(subset=[datefield]).copy()
    if z.empty: return pd.DataFrame(columns=['Mes',*STATES,'Total','Avance %'])
    z['Mes']=z[datefield].dt.to_period('M').astype(str)
    p=pd.crosstab(z['Mes'],z['Estado']).reindex(columns=STATES,fill_value=0)
    p=p.reindex(pd.period_range(p.index.min(),p.index.max(),freq='M').astype(str),fill_value=0)
    p['Total']=p.sum(axis=1)
    p['Avance %']=(100*p['Actualizado']/p['Total'].replace(0,float('nan'))).fillna(0).round(1)
    return p.rename_axis('Mes').rename_axis(None,axis=1).reset_index()

def export_xlsx(tables):
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine='openpyxl') as w:
        for name, df in tables.items():
            z=df.copy()
            for c in z.columns:
                if pd.api.types.is_object_dtype(z[c]) or pd.api.types.is_string_dtype(z[c]):
                    def safe(v):
                        if isinstance(v,(list,tuple)): v=', '.join(map(str,v))
                        if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')): return "'"+v
                        return v
                    z[c]=z[c].map(safe)
            z.to_excel(w,sheet_name=name[:31],index=False)
            ws=w.sheets[name[:31]]; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            from openpyxl.styles import Font, PatternFill
            for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='153B59')
            for col in ws.columns:
                sample=list(col)[:150]; ws.column_dimensions[col[0].column_letter].width=min(65,max(13,max(len(str(c.value or '')) for c in sample)+2))
    return buf.getvalue()

def signature(config):
    return hashlib.sha256(json.dumps(config,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def db_connect(path):
    con=sqlite3.connect(path,timeout=15)
    con.execute('PRAGMA foreign_keys=ON')
    con.executescript('''CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, series TEXT NOT NULL, stamp TEXT NOT NULL, config TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS cases(snapshot_id INTEGER NOT NULL REFERENCES snapshots(id), case_key TEXT NOT NULL, state TEXT NOT NULL, PRIMARY KEY(snapshot_id,case_key));
    CREATE INDEX IF NOT EXISTS series_idx ON snapshots(series,id);''')
    return con

def save_snapshot(path, series, config, df):
    if not series.strip(): raise ValueError('Escribe un nombre de serie.')
    if df.empty: raise ValueError('No se guarda una captura vacía.')
    con=db_connect(path)
    try:
        with con:
            prev=con.execute('SELECT id, config FROM snapshots WHERE series=? ORDER BY id DESC LIMIT 1',(series,)).fetchone()
            now=dict(zip(df['Caso'],df['Estado']))
            if prev:
                if prev[1]!=config:
                    try:
                        prior=json.loads(prev[1]); current=json.loads(config)
                        prior_map=prior.pop('mapping'); current_map=current.pop('mapping')
                        if prior!=current or any(prior_map[k]!=current_map[k] for k in prior_map.keys() & current_map.keys()): raise ValueError()
                        config=json.dumps({**current,'mapping':{**prior_map,**current_map}},sort_keys=True,ensure_ascii=False)
                    except (TypeError,ValueError,KeyError):
                        raise ValueError('Esta serie tiene otra configuración o reclasificaste un estado anterior. Usa otro nombre de serie.') from None
                before=dict(con.execute('SELECT case_key,state FROM cases WHERE snapshot_id=?',(prev[0],)))
                if before==now: return None
            stamp=datetime.now(timezone(timedelta(hours=-5))).isoformat(timespec='microseconds')
            cur=con.execute('INSERT INTO snapshots(series,stamp,config) VALUES (?,?,?)',(series,stamp,config))
            sid=cur.lastrowid
            con.executemany('INSERT INTO cases VALUES (?,?,?)',[(sid,k,v) for k,v in now.items()])
            return sid
    finally: con.close()

def history(path,series):
    con=db_connect(path)
    try:
        h=pd.read_sql_query('''SELECT s.id,s.stamp,c.state,COUNT(*) n FROM snapshots s JOIN cases c ON s.id=c.snapshot_id WHERE s.series=? GROUP BY s.id,s.stamp,c.state ORDER BY s.id''',con,params=(series,))
        if h.empty: return pd.DataFrame(columns=['id','Fecha',*STATES,'Total','Avance %']),pd.DataFrame(columns=['Caso','Antes','Después','Tipo'])
        p=h.pivot(index=['id','stamp'],columns='state',values='n').fillna(0).reindex(columns=STATES,fill_value=0).astype(int).reset_index().rename(columns={'stamp':'Fecha'})
        p.columns.name=None
        p['Total']=p[STATES].sum(axis=1); p['Avance %']=(100*p['Actualizado']/p['Total']).round(1)
        changes=[]
        if len(p)>1:
            a,b=p['id'].iloc[-2:]
            old=dict(con.execute('SELECT case_key,state FROM cases WHERE snapshot_id=?',(int(a),)))
            new=dict(con.execute('SELECT case_key,state FROM cases WHERE snapshot_id=?',(int(b),)))
            for k in sorted(old.keys()|new.keys()):
                if old.get(k)==new.get(k): continue
                typ='Nuevo en captura' if k not in old else 'Ausente en captura' if k not in new else 'Cambio de estado'
                changes.append((k,old.get(k,'—'),new.get(k,'—'),typ))
        return p,pd.DataFrame(changes,columns=['Caso','Antes','Después','Tipo'])
    finally: con.close()
