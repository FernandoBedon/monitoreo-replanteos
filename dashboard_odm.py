"""DATOS TÉCNICOS — dashboard de estados DT y tipos de observación."""
from pathlib import Path
import io, hashlib
from datetime import datetime, timezone, timedelta
import pandas as pd
import streamlit as st
from core import norm,celltext,export_xlsx
from gestion_core import DT_ESTADOS,pivot_lcl,obs_summary,obs_parts,observation_names
from obras_pendientes import OBRA_LABELS,OBRA_COLORS,obra_masks
from conciliacion import reconcile,tipo_default,audit_detail
from datos_referencia import tabla_estados,tabla_observaciones,conteo_obras
from visual import (CSS,OBS_COLORS,header_html,chart_title,state_cards_html,state_legend_html,works_legend_html,
                    bar_figure,donut_figure,get_color,display_state,safe,sorted_distribution)

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='DATOS TÉCNICOS | Monitoreo y control de replanteos',page_icon='⚡',layout='wide',initial_sidebar_state='collapsed')
st.markdown(CSS,unsafe_allow_html=True)
st.markdown(header_html(),unsafe_allow_html=True)

@st.cache_data(show_spinner=False,max_entries=5)
def sheets(data): return pd.ExcelFile(io.BytesIO(data)).sheet_names

@st.cache_data(show_spinner=False,max_entries=5)
def load(data,kind,sheet,header):
    if kind=='csv':
        for enc in ['utf-8-sig','cp1252']:
            try: return pd.read_csv(io.BytesIO(data),sep=None,engine='python',encoding=enc,header=header,dtype=object)
            except UnicodeDecodeError: continue
        raise ValueError('No se pudo interpretar el CSV.')
    return pd.read_excel(io.BytesIO(data),sheet_name=sheet,header=header,dtype=object,engine='openpyxl')

def guess(cols, aliases):
    for alias in aliases:
        for c in cols:
            if norm(c)==norm(alias): return c
    for alias in aliases:
        for c in cols:
            if norm(alias) in norm(c): return c
    return None

def graph(fig,key):
    st.plotly_chart(fig,use_container_width=True,key=key,config={
        'displaylogo':False,'displayModeBar':False,'responsive':True,'scrollZoom':False
    },theme=None)

def section(title):
    st.markdown(f'<div class="dt-section">{safe(title)}</div>',unsafe_allow_html=True)
def spacer():
    st.markdown('<div class="dt-spacer"></div>',unsafe_allow_html=True)
def subtitle(title,description=''):
    st.markdown(chart_title(title,description),unsafe_allow_html=True)

st.sidebar.title('Configuración')
source=st.sidebar.radio('Fuente de datos',['Datos de referencia','Cargar Excel / CSV'],index=0)
reference=source=='Datos de referencia'
if reference:
    ctx='referencia'
    table=tabla_estados()
    total=int(table['Cuenta de LCL Obras'].sum())
    st.selectbox('Proyecto/PTO',['Todos los proyectos'],key=ctx+'projects',disabled=True)
else:
    file=st.sidebar.file_uploader('Archivo de origen',type=['xlsx','xlsm','csv'])
    if file is None:
        st.info('Selecciona un archivo en el panel izquierdo. El Excel original no se modifica.');st.stop()
    data=file.getvalue();filename=file.name;kind='csv' if filename.lower().endswith('.csv') else 'excel'
    try:
        sheet=st.sidebar.selectbox('Hoja de trabajo',sheets(data)) if kind=='excel' else None
        header=int(st.sidebar.number_input('Fila de encabezados',min_value=1,max_value=100,value=1))-1 if kind=='excel' else 0
        with st.spinner('Leyendo los datos...'): raw=load(data,kind,sheet,header)
    except Exception as exc:
        st.error(f'No se pudo leer el archivo: {exc}');st.stop()
    raw.columns=[str(c) for c in raw.columns]
    cols=list(raw.columns)
    if raw.empty or len(cols)<2:
        st.error('No se encontraron filas de datos. Verifica la hoja y la fila de encabezados.');st.stop()
    ctx=hashlib.sha256((filename+str(sheet)+str(header)+repr(cols)).encode()).hexdigest()[:12]

    st.sidebar.divider()
    st.sidebar.subheader('Columnas del Excel')
    def pick(label,aliases,key,choices=None):
        options=[None]+list(cols if choices is None else choices);default=guess(options[1:],aliases)
        return st.sidebar.selectbox(label,options,index=options.index(default) if default in options else 0,
            format_func=lambda x:'Seleccionar columna' if x is None else str(x),key=ctx+key)
    estado=pick('Estado de dibujo DT',['Estado de dibujo DT','Estado de dibujo','Estado operativo','Estado'],'status')
    lcl=pick('Campo a contar',['LCL Obras','LCL Obra'],'lcl')
    project=pick('Proyecto/PTO',['Proyecto/pto','Proyecto / PTO','Proyecto','ID obra'],'project',[c for c in cols if c not in (estado,lcl)])
    obs=pick('Tipos de observación',['Tipos de observación','Tipo de observación','Tipos de observaciones','Tipo de observaciones','Observaciones Applus','Tipos observacion','Observaciones'],'obs',[c for c in cols if c not in (estado,lcl,project)])
    if estado is None or lcl is None:
        st.warning('Selecciona las columnas Estado de dibujo DT y LCL Obras para calcular los indicadores.');st.stop()
    if estado==lcl:
        st.error('La columna de estado y el campo a contar deben ser diferentes.');st.stop()
    split=False;comma=False
    if obs:
        with st.sidebar.expander('Separación de varios tipos',expanded=False):
            split=st.checkbox('Separar con punto y coma, barra vertical o salto de línea',value=False,key=ctx+'split')
            comma=st.checkbox('Separar también por coma',value=False,key=ctx+'comma') if split else False
    st.sidebar.caption(f'{len(raw):,} filas en el archivo original.')
    with st.sidebar.expander('Vista previa del archivo'):
        st.dataframe(raw.head(8),hide_index=True,use_container_width=True)

    # Filter is shared by all three sections.
    if project:
        projects=sorted(raw[project].map(celltext).unique(),key=lambda v:(v=='',v))
        chosen=st.multiselect('Proyecto/PTO',projects,format_func=lambda v:v or '(Sin proyecto)',
               placeholder='Todos los proyectos',key=ctx+'projects',help='Si no seleccionas ningún proyecto, se analiza el archivo completo.')
    else:
        chosen=[]
        st.caption('No se seleccionó columna de Proyecto/PTO; se analiza toda la base.')

    table,variants,total,filtered=pivot_lcl(raw,estado,lcl,project,chosen)
section('CONTROL GENERAL')
st.markdown(state_cards_html(table),unsafe_allow_html=True)
extras=table.loc[~table['Estado de dibujo DT'].isin(DT_ESTADOS),'Cuenta de LCL Obras'].sum()
if extras:
    st.warning(f'{int(extras):,} registros tienen estados adicionales o vacíos; se conservan para que coincida el total.')

def ring_with_legend(labels,values,colors,part,title,center_label,legend,percentages=False):
    # One chart, one adjacent legend, without duplicate bars.
    with st.container(border=True):
        subtitle(title)
        left,right=st.columns([1.06,1] if percentages else [1,1.12],gap='medium',vertical_alignment='center')
        with left:
            graph(donut_figure(labels,values,colors,center_label,height=422 if percentages else 365,percentages=percentages),ctx+part+'_donut')
        with right:
            st.markdown(legend,unsafe_allow_html=True)

labels=table['Estado de dibujo DT'].tolist()
values=table['Cuenta de LCL Obras'].tolist()
colors=[get_color(c) for c in labels]
if total:
    display_labels,ordered_values,ordered_colors=sorted_distribution([display_state(l) for l in labels],values,colors)
    ring_with_legend(display_labels,ordered_values,ordered_colors,'state','Distribución por estado','LCL OBRAS',
                     state_legend_html(display_labels,ordered_values,ordered_colors),percentages=True)
else:
    st.info('No hay registros con LCL Obras para los proyectos seleccionados.')

with st.expander('Tabla dinámica y exportación',expanded=False):
    display=pd.concat([table[['Estado de dibujo DT','Cuenta de LCL Obras']],pd.DataFrame([{'Estado de dibujo DT':'TOTAL GENERAL','Cuenta de LCL Obras':total}])],ignore_index=True)
    display['Estado de dibujo DT']=display['Estado de dibujo DT'].map(display_state)
    display['Participación (%)']=(100*display['Cuenta de LCL Obras']/total).round(2) if total else 0.0
    st.dataframe(display,hide_index=True,use_container_width=True,height=min(550,44+34*len(display)),
        column_config={'Estado de dibujo DT':st.column_config.TextColumn('Estado de dibujo DT',width='large'),
        'Cuenta de LCL Obras':st.column_config.NumberColumn('Cantidad',format='%d',width='medium'),
        'Participación (%)':st.column_config.NumberColumn('Participación (%)',format='%.2f',width='small')},row_height=33)
    tables={'Estados DT':display}
    if reference:
        tables['Fuente']=pd.DataFrame({'Fuente':['Cifras consolidadas de las capturas proporcionadas por el usuario.']})
    else:
        tables['Valores originales']=variants
    st.download_button('Descargar tabla de estados (.xlsx)',export_xlsx(tables),'estados_dibujo_DT.xlsx',key=ctx+'download_state')
    if not reference:
        subtitle('Valores originales de los estados')
        st.dataframe(variants,hide_index=True,use_container_width=True)

spacer()
section('TIPOS DE OBSERVACIÓN')
scope='Solo OBSERVADO'
obs_table=None
if reference:
    st.radio('Registros a analizar',['Solo OBSERVADO','Todos los estados'],index=0,horizontal=True,key=ctx+'obs_scope',disabled=True)
    st.caption('Incidencias registradas en la selección de estados; no representan el total de obras pendientes por fechas.')
    obs_table=tabla_observaciones()
elif not obs:
    st.info('Selecciona la columna de tipos de observación en la configuración.')
else:
    scope=st.radio('Registros a analizar',['Solo OBSERVADO','Todos los estados'],index=0,horizontal=True,key=ctx+'obs_scope')
    st.caption('Incidencias registradas en la selección de estados; no representan el total de obras pendientes por fechas.')
    obs_df=filtered[filtered['_dt_state'].eq('OBSERVADO')].copy() if scope=='Solo OBSERVADO' else filtered.copy()
    names=observation_names(obs_df[obs],split,comma)
    obs_df['_tipos']=obs_df[obs].map(lambda v:tuple(names[t] for t in obs_parts(v,split,comma)))
    obs_table=obs_summary(obs_df)[['Tipo de observación','Casos']]

if obs_table is not None:
    if obs_table.empty:
        st.info('No hay tipos de observación registrados en la selección.')
    else:
        all_names=obs_table['Tipo de observación'].tolist()
        all_values=obs_table['Casos'].tolist()
        all_colors=[OBS_COLORS[i%len(OBS_COLORS)] for i in range(len(all_names))]
        n=len(obs_table)
        if n>12:
            limit=st.selectbox('Tipos visibles en el gráfico',sorted(set([12,min(20,n),min(30,n)])),index=0,key=ctx+'obs_limits')
            if limit<n: st.caption(f'Se muestran los {limit} tipos más frecuentes de {n}.')
        else:
            limit=n
        with st.container(border=True):
            subtitle('Cantidad por tipo de observación')
            graph(bar_figure(all_names[:limit],all_values[:limit],all_colors[:limit]),ctx+'obs_bars')

spacer()
section('CONTROL DE OBRAS')
show_works=st.toggle('Mostrar gráficos de obras',value=True,key=ctx+'show_works')
if show_works:
    if reference:
        obra_counts=conteo_obras()
        ring_with_legend(OBRA_LABELS,obra_counts,OBRA_COLORS,'works','Distribución de obras pendientes','PENDIENTES',
                         works_legend_html(OBRA_LABELS,obra_counts,OBRA_COLORS))
        with st.expander('Validar coincidencias entre obras y observaciones',expanded=False):
            st.info('Carga el Excel de origen para validar coincidencias y descargar el detalle por LCL.')
    else:
        with st.sidebar:
            st.subheader('Fechas de obras')
        date_choices=[c for c in cols if c not in (estado,lcl,project,obs)]
        ejec=pick('Fecha de ejecución de la reforma',['Fecha de ejecución de la reforma','Fecha ejecución de la reforma','Fecha de ejecución','Fecha ejecución'],'exec_date',date_choices)
        repl=pick('Fecha de replanteo disponible',['Fecha de replanteo disponible','Fecha replanteo disponible'],'rep_date',[c for c in date_choices if c!=ejec])
        today=datetime.now(timezone(timedelta(hours=-5))).date()
        cutoff=st.sidebar.date_input('Fecha de corte de obras',today,key=ctx+'cutoff',help='Se cuentan filas con LCL Obras, no obras únicas. El corte define si una fecha ya se cumplió.')
        if not ejec or not repl:
            st.info('Selecciona las columnas de ejecución y replanteo en el panel izquierdo para calcular ambas categorías.')
        else:
            masks=obra_masks(filtered,ejec,repl,cutoff)
            obra_counts=[int(masks.por_ejecutar.sum()),int(masks.sin_replanteo.sum())]
            unknown=int(masks.fecha_invalida.sum())
            if unknown:
                st.warning(f'{unknown:,} registros tienen fechas inválidas que impiden clasificarlos. No están incluidos en los gráficos.')
            if sum(obra_counts)>0:
                ring_with_legend(OBRA_LABELS,obra_counts,OBRA_COLORS,'works','Distribución de obras pendientes','PENDIENTES',
                                 works_legend_html(OBRA_LABELS,obra_counts,OBRA_COLORS))
            else:
                st.info('No se encontraron obras pendientes en las dos categorías para la selección.')
            with st.expander('Validar coincidencias entre obras y observaciones',expanded=False):
                st.caption('Control de obras: todos los estados DT, según las fechas. Observaciones: según el tipo registrado y el alcance seleccionado arriba. El cruce compara las mismas filas con LCL Obras, sin modificar el Excel.')
                audit_names=observation_names(raw[obs],split,comma) if obs else {}
                default=tipo_default(audit_names)
                if audit_names:
                    options=[None]+sorted(audit_names,key=lambda x:audit_names[x].casefold())
                    typ=st.selectbox('Tipo de observación a contrastar',options,index=options.index(default),
                                     format_func=lambda x:audit_names.get(x,'Seleccionar tipo'),
                                     key=ctx+'compare_type'+hashlib.sha256(repr((obs,split,comma,options)).encode()).hexdigest()[:10])
                else:
                    typ=None
                compare=bool(obs and typ in audit_names)
                numbers,by_state,audit=reconcile(filtered,masks,obs,typ,scope=='Solo OBSERVADO',split,comma)
                if compare:
                    summary=pd.DataFrame({
                        'Indicador':['Ejecutadas sin replanteo (por fechas)',
                                     f'{audit_names[typ]} ({scope})',
                                     'Coincidencias entre ambos indicadores',
                                     'Pendientes por fechas sin coincidencia en observaciones',
                                     'Observaciones seleccionadas fuera del pendiente por fechas'],
                        'Cantidad':[numbers['pendientes'],numbers['tipo_seleccion'],numbers['coinciden'],
                                    numbers['pendientes_fuera_tipo'],numbers['tipo_fuera_pendientes']]})
                    if scope=='Solo OBSERVADO':
                        summary=pd.concat([summary,pd.DataFrame([{'Indicador':f'{audit_names[typ]} (todos los estados)',
                                                                  'Cantidad':numbers['tipo_todos_estados']}])],ignore_index=True)
                    st.dataframe(summary,hide_index=True,use_container_width=True,
                                 column_config={'Indicador':st.column_config.TextColumn(width='large'),'Cantidad':st.column_config.NumberColumn(format='%d')})
                else:
                    summary=pd.DataFrame({'Indicador':['Ejecutadas sin replanteo (por fechas)'],'Cantidad':[numbers['pendientes']]})
                    st.info('Selecciona un tipo de observación para calcular las coincidencias. El desglose por estado está disponible de todas formas.')
                subtitle('Desglose de ejecutadas sin replanteo por estado DT')
                by_state['Estado de dibujo DT']=by_state['Estado de dibujo DT'].map(display_state)
                st.dataframe(by_state,hide_index=True,use_container_width=True)
                review=int((masks.sin_replanteo & filtered['_dt_state'].isin(['ACTUALIZADO','DESESTIMADO'])).sum())
                if review:
                    st.warning(f'{review:,} registros pendientes por fechas figuran como ACTUALIZADO o DESESTIMADO. Conviene revisar sus fechas y estado antes de validar el indicador.')
                detail=audit_detail(filtered,audit,lcl,estado,ejec,repl,project,obs,compare)
                criteria=pd.DataFrame({'Parámetro':['Archivo de origen','Hoja de trabajo','Fecha de corte',
                          'Proyectos/PTO','Alcance observaciones','Tipo comparado','Unidad de conteo'],
                          'Valor':[filename,sheet or '(CSV)',cutoff.isoformat(),', '.join(chosen) if chosen else 'Todos',
                                   scope,audit_names.get(typ,'Sin selección'),'Filas con LCL Obras no vacío (no identificadores únicos)']})
                st.download_button('Descargar validación con detalle LCL (.xlsx)',
                                   export_xlsx({'Cruce indicadores':summary,'Desglose por estado':by_state,'Detalle LCL':detail,'Criterios':criteria}),
                                   'validacion_obras_observaciones.xlsx',key=ctx+'audit_download')

