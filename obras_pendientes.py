"""Dos categorías de obra sobre el mismo conjunto de filas LCL del dashboard."""
from __future__ import annotations
import pandas as pd
from core import datecol, norm

OBRA_LABELS=['OBRAS POR EJECUTAR','OBRAS EJECUTADAS SIN REPLANTEO']
OBRA_COLORS=['#2563eb','#d97706']
VACIOS={'','-','--','n/a','na','s/d','sin dato','sin fecha','no aplica','null','none','nat'}

def parse_dates(s):
    missing=s.map(norm).isin(VACIOS)
    dates=datecol(s.where(~missing)).dt.normalize()
    dates=dates.where(dates.dt.year.between(1900,2100))
    invalid=~missing & dates.isna()
    return dates,missing,invalid

def obra_masks(filtered,ejec,rep,cutoff):
    """Cada fila LCL se evalúa una sola vez; las fechas inválidas no son vacíos."""
    if ejec==rep:
        raise ValueError('Selecciona dos columnas de fecha diferentes.')
    day=pd.Timestamp(cutoff).normalize()
    a,empty_a,bad_a=parse_dates(filtered[ejec])
    b,empty_b,bad_b=parse_dates(filtered[rep])
    future=empty_a | (a.notna() & a.gt(day))
    executed=a.notna() & a.le(day)
    pending=executed & (empty_b | (b.notna() & b.gt(day)))
    # Solo fechas inválidas que impiden determinar estas dos categorías.
    unknown=bad_a | (executed & bad_b)
    return pd.DataFrame({"por_ejecutar":future,"sin_replanteo":pending,"fecha_invalida":unknown},index=filtered.index)

def pendientes_obras(filtered,ejec,rep,cutoff):
    masks=obra_masks(filtered,ejec,rep,cutoff)
    return [int(masks.por_ejecutar.sum()),int(masks.sin_replanteo.sum())],int(masks.fecha_invalida.sum())
