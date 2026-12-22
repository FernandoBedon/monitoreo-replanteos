"""Reconciliación fila a fila: indicador por fechas frente a una observación registrada."""
from __future__ import annotations
import pandas as pd
from gestion_core import obs_parts, observation_names
from core import norm

PRP_TIPOS=('falta plano de replanteo','falta plano de replanteos',
           'falta de plano de replanteo','falta de plano de replanteos')

def tipo_default(names):
    return next((k for k in PRP_TIPOS if k in names),None)

def reconcile(filtered, masks, obs=None, selected_type=None, only_observed=True, split=False, comma=False):
    """Use EXACTLY the same date and type masks as the dashboard.
    Counts are nonempty-LCL rows, not distinct IDs or rewritten states.
    """
    if not masks.index.equals(filtered.index):
        raise ValueError('La validación requiere las mismas filas que el control de obras.')
    pending=masks['sin_replanteo']
    states=filtered['_dt_state']
    scope_mask=states.eq('OBSERVADO') if only_observed else pd.Series(True,index=filtered.index)
    f=pd.DataFrame({'Estado de dibujo DT':states,'Ejecutadas sin replanteo':pending.astype(int)})
    comparison=bool(obs and selected_type)
    if comparison:
        match=filtered[obs].map(lambda v:selected_type in obs_parts(v,split,comma))
        in_scope=match & scope_mask
    else:
        match=pd.Series(False,index=filtered.index)
        in_scope=match.copy()
    common=pending & in_scope
    if comparison:
        f['Pendientes con tipo registrado (todos los estados)']=(pending & match).astype(int)
        f['Coinciden con selección de observaciones']=common.astype(int)
        f['Pendientes sin coincidencia en selección']=(pending & ~in_scope).astype(int)
    grouped=f.groupby('Estado de dibujo DT',as_index=False).sum(numeric_only=True)
    grouped=grouped[grouped['Ejecutadas sin replanteo'].gt(0)].sort_values('Ejecutadas sin replanteo',ascending=False,kind='stable')
    total_row={'Estado de dibujo DT':'TOTAL GENERAL',**{c:int(grouped[c].sum()) for c in grouped.columns if c!='Estado de dibujo DT'}}
    grouped=pd.concat([grouped,pd.DataFrame([total_row])],ignore_index=True)
    numbers={'pendientes':int(pending.sum()),'tipo_seleccion':int(in_scope.sum()),
             'coinciden':int(common.sum()),'pendientes_fuera_tipo':int((pending & ~in_scope).sum()),
             'tipo_fuera_pendientes':int((in_scope & ~pending).sum()),
             'tipo_todos_estados':int(match.sum())}
    audit=pd.DataFrame({'Pendiente por fechas':pending,'Tipo registrado':match,
                        'En selección de observaciones':in_scope,'Coincide':common,
                        'Fecha inválida':masks['fecha_invalida']},index=filtered.index)
    audit['Clasificación por fechas']='No pertenece a las dos categorías'
    audit.loc[masks['por_ejecutar'],'Clasificación por fechas']='Por ejecutar'
    audit.loc[pending,'Clasificación por fechas']='Ejecutada sin replanteo'
    audit.loc[masks['fecha_invalida'],'Clasificación por fechas']='Fecha inválida'
    audit['Revisión sugerida']=''
    audit.loc[pending & states.isin(['ACTUALIZADO','DESESTIMADO']),'Revisión sugerida']='Verificar estado DT y fechas'
    audit.loc[in_scope & ~pending,'Revisión sugerida']='Verificar observación y clasificación por fechas'
    return numbers,grouped,audit

def audit_detail(filtered,audit,lcl,estado,ejec,repl,project=None,obs=None,compare=False):
    # Export the union of pending rows and observation rows; preserve repeat LCLs.
    keep=audit['Pendiente por fechas'] | audit['En selección de observaciones']
    f=filtered.loc[keep]
    detail=pd.DataFrame({'LCL Obras':f[lcl],'Estado de dibujo DT':f[estado],
                         'Fecha de ejecución de la reforma':f[ejec],
                         'Fecha de replanteo disponible':f[repl]},index=f.index)
    if project:
        detail.insert(0,'Proyecto/PTO',f[project])
    if obs:
        detail['Tipo de observación original']=f[obs]
    if compare:
        columns=['Clasificación por fechas','Pendiente por fechas','Tipo registrado','En selección de observaciones','Coincide','Revisión sugerida']
    else:
        columns=['Clasificación por fechas','Pendiente por fechas','Revisión sugerida']
    return pd.concat([detail,audit.loc[keep,columns]],axis=1).reset_index(drop=True)
