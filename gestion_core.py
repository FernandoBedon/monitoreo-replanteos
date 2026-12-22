"""Clasificación de gestión y tipos de observación, independientes de las fechas."""
from __future__ import annotations
import re
import pandas as pd
from core import STATES, COLORS, codes, norm, celltext, status_label, suggested

MULTIPLES='Estados múltiples'
ESTADOS_GESTION=[*STATES,MULTIPLES]
COLORES_GESTION={**COLORS,MULTIPLES:'#cb4f97'}
VACIO_OBS={'','-','--','n/a','na','s/d','sin dato','sin observacion','sin observaciones','ninguna','ninguno','no aplica','null','none'}

def obs_parts(value, split=False, comma=False):
    """One full label unless separators were expressly enabled."""
    s=celltext(value)
    pattern=r'[;|\n\r,]+' if comma else r'[;|\n\r]+'
    parts=re.split(pattern,s) if split else [s]
    return tuple(dict.fromkeys(norm(p) for p in parts if norm(p) not in VACIO_OBS))

def observation_names(values,split=False,comma=False):
    names={}
    pattern=r'[;|\n\r,]+' if comma else r'[;|\n\r]+'
    for val in values:
        s=celltext(val)
        for part in re.split(pattern,s) if split else [s]:
            n=norm(part)
            if n not in VACIO_OBS: names.setdefault(n,' '.join(part.split()))
    return names

def attach_gestion(raw, ident, state=None, obs=None, mapping=None, split=False, comma=False):
    """A single output per ID. Conflicting nonempty states are visible, not guessed."""
    key=raw[ident].map(lambda x:', '.join(codes(x)))
    d=pd.DataFrame({'ID obra':key})
    if state:
        original=raw[state].map(celltext)
        d['Estado original']=original
        d['_estado']=original.map(lambda s: '' if norm(s) in ('','-','n/a','sin dato') else (mapping or {}).get(status_label(s),suggested(status_label(s))))
    if obs:
        d['_tipos']=raw[obs].map(lambda s: obs_parts(s,split,comma))
    groups=d[d['ID obra'].ne('')].groupby('ID obra',sort=False)
    result=groups.size().rename('_n').to_frame().drop(columns='_n')
    if state:
        def combine(x):
            v=set(x)-{''}
            return MULTIPLES if len(v)>1 else next(iter(v)) if v else 'Sin clasificar'
        result['Estado gestión']=groups['_estado'].agg(combine)
        result['Estado gestión original']=groups['Estado original'].agg(lambda x: ' | '.join(dict.fromkeys(v for v in x if v)))
    if obs:
        result['_tipos']=groups['_tipos'].agg(lambda x: tuple(sorted({a for row in x for a in row})))
        # Prefer source spelling, ignoring case and accents for grouping.
        names=observation_names(raw[obs],split,comma)
        result['_tipos']=result['_tipos'].map(lambda x:tuple(names[a] for a in x))
        result['Tipos de observación']=result['_tipos'].map(lambda xs:' | '.join(xs))
    return result.reset_index()

def obs_summary(df, column='_tipos'):
    mixed=df[column].explode().dropna()
    counts=mixed.value_counts().rename_axis('Tipo de observación').reset_index(name='Casos')
    counts['% de incidencias']=(100*counts.Casos/counts.Casos.sum()).round(2) if len(counts) else pd.Series(dtype=float)
    total=len(df)
    counts['% de casos seleccionados']=(100*counts.Casos/total).round(2) if total else pd.Series(dtype=float)
    return counts

def state_summary(df,column='Estado gestión'):
    state_order=ESTADOS_GESTION if MULTIPLES in set(df[column]) else STATES
    counts=df[column].value_counts().reindex(state_order,fill_value=0)
    out=pd.DataFrame({'Estado':state_order,'Casos':counts.to_numpy()})
    out['%']=(100*out.Casos/len(df)).round(1) if len(df) else 0.0
    return out

DT_ESTADOS=['ACTUALIZADO','DESESTIMADO','EN EJECUCION DE OBRA','EN PROCESO','NO HAY PRP','OBSERVADO','PLANOS IDENTIFICADOS']
DT_COLORS=dict(zip(DT_ESTADOS,['#16a36c','#64748b','#2563eb','#0e9fbd','#8b5cf6','#e5a12a','#db2777']))

def dt_label(value):
    # Normalize invisible separators that can cause duplicate pivot rows.
    s=celltext(value).replace('\u200b','').replace('\ufeff','').replace('\u200e','').replace('\u200f','')
    label=norm(s).upper() or '(SIN ESTADO)'
    if label in ('NO HAY PLANO DE REPLANTEO','NO HAY PLANO DE REPLANTEOS'):
        return 'NO HAY PRP'
    return label

def pivot_lcl(raw, estado, lcl, project=None, selected=()):
    """Excel-style count of nonempty LCL Obras values, without deduplicating rows."""
    z=raw
    if project and selected: z=z[z[project].map(celltext).isin(selected)]
    mask=z[lcl].notna() & z[lcl].map(lambda v:str(v)!='')
    z=z[mask].copy()
    # Count all entries, even if the same LCL or project repeats.
    z['_dt_state']=z[estado].map(dt_label)
    counts=z['_dt_state'].value_counts()
    labels=[*DT_ESTADOS,*sorted(set(counts.index)-set(DT_ESTADOS))]
    t=pd.DataFrame({'Estado de dibujo DT':labels,'Cuenta de LCL Obras':counts.reindex(labels,fill_value=0).to_numpy()})
    total=len(z)
    t['Porcentaje']=(100*t['Cuenta de LCL Obras']/total).round(2) if total else 0.0
    orig=z[estado].map(lambda x:'(VACÍO)' if pd.isna(x) or str(x)=='' else repr(str(x)))
    a=pd.DataFrame({'Estado agrupado':z['_dt_state'],'Valor original (incluye espacios)':orig})
    variants=a.value_counts(sort=False).rename('Cuenta de LCL Obras').reset_index()
    return t,variants,total,z
