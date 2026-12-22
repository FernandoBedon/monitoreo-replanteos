"""Diseño ejecutivo: tarjetas, anillos con leyendas y barras de observaciones."""
from html import escape
from pathlib import Path
from base64 import b64encode
import textwrap
import plotly.graph_objects as go
from gestion_core import DT_COLORS

INK='#15354D'
MUTED='#536B7B'
OBS_COLORS=['#087d6a','#2563eb','#db2777','#d97706','#7859c9','#0e9fbd','#bd4551','#64748b','#388445','#9a6b37','#6544a6','#0d7490','#be185d','#a16207','#4f46e5','#0f766e']
FONT='Arial, sans-serif'
CSS=r'''
<style>
:root {--ink:#15354d;--muted:#536b7b;--edge:#dce6ec;}
.stApp {background:#f3f6f8;}
[data-testid="stMainBlockContainer"], .block-container {max-width:1530px;padding:70px 38px 46px;}
[data-testid="stSidebar"] {border-right:1px solid #dce6ec}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label p {font-size:14px;}
[data-testid="stWidgetLabel"] p {font-size:14px;font-weight:650;}
[data-testid="stMarkdownContainer"] p {color:var(--ink);}
[data-testid="stPlotlyChart"] {margin:0;}
[data-testid="stVerticalBlockBorderWrapper"] {margin:0 0 8px;}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stVerticalBlockBorderWrapper"] > div {background:#fff;border-color:#dce6ec!important;border-radius:15px!important;}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .dt-chart-title):has(> [data-testid="stHorizontalBlock"] .dt-legend),[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .dt-chart-title):has(> [data-testid="stHorizontalBlock"] .dt-work-legend),[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .dt-chart-title):has(> [data-testid="stElementContainer"] [data-testid="stPlotlyChart"]) {background:#fff;border-radius:15px;}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button {font-weight:700;font-size:14px;border-radius:8px;min-height:39px;}
[data-testid="stDataFrame"] {border-radius:10px;}
.dt-header {display:flex;align-items:center;justify-content:space-between;gap:24px;position:relative;overflow:hidden;background:#12354d;color:#fff;padding:29px 36px 27px;border-radius:16px;border-bottom:4px solid #1eac91;margin:0 0 8px;box-shadow:0 5px 18px #16394c12;}
.dt-header-copy {position:relative;z-index:1;flex:1;min-width:0;}
.dt-logo-card {width:172px;height:91px;flex:0 0 172px;background:#fff;border-radius:10px;display:flex;justify-content:center;align-items:center;overflow:hidden;position:relative;z-index:1;}
.dt-logo-card img {display:block;width:234px;max-width:none;height:auto;object-fit:contain;flex:none;clip-path:inset(0 0 5px 0);}
.dt-header:after {content:"";position:absolute;right:-80px;top:-175px;width:390px;height:390px;border:1px solid #3e70856b;box-shadow:0 0 0 34px #ffffff06,0 0 0 68px #ffffff04;border-radius:50%;pointer-events:none;}
.dt-area {font-family:Arial,sans-serif;font-size:clamp(34px,3.45vw,52px);font-weight:850;letter-spacing:.025em;line-height:1.08;margin:0 0 11px;color:#fff;}
.dt-title {font-family:Arial,sans-serif;font-size:clamp(17px,1.65vw,23px);font-weight:650;letter-spacing:.035em;line-height:1.3;color:#c2e6e5;}
.dt-section {margin:17px 0 3px;border-left:4px solid #087d6a;padding:3px 0 3px 11px;font-size:24px;line-height:1.2;font-weight:800;color:var(--ink);letter-spacing:-.015em;}
.dt-spacer {height:14px;}
.dt-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:3px 0 12px;}
.dt-kpi {min-width:0;padding:17px 18px 16px;border:1px solid #dce2e6;border-radius:12px;background:#fff;box-shadow:0 2px 6px #16394c08;min-height:112px;display:flex;flex-direction:column;justify-content:space-between;gap:13px;}
.dt-kpi-label {font-weight:750;font-size:13px;line-height:1.28;color:#375265;letter-spacing:.018em;min-height:33px;display:flex;align-items:flex-start;gap:8px;overflow-wrap:anywhere;}
.dt-kpi-value {font-size:clamp(27px,2.55vw,38px);line-height:1.08;letter-spacing:-.045em;color:var(--ink);font-weight:800;white-space:nowrap;font-variant-numeric:tabular-nums;}
.dt-kpi-total {background:#fff;border-color:#b9c2c9;border-width:2px;box-shadow:0 2px 6px #16394c0a;}
.dt-kpi-total .dt-kpi-label {color:var(--ink);}
.dt-kpi-total .dt-kpi-value {font-weight:850;}
.dt-chart-title {font-size:20px;line-height:1.25;font-weight:800;color:var(--ink);margin:5px 0 4px;letter-spacing:-.015em;}
.dt-legend {padding:2px 0;display:flex;flex-direction:column;gap:0;}
.dt-legend-head,.dt-legend-row {display:grid;grid-template-columns:minmax(0,1fr) minmax(65px,auto) 80px;align-items:center;gap:12px;padding:11px 5px;}
.dt-legend-head {font-size:12px;letter-spacing:.045em;text-transform:uppercase;font-weight:750;color:var(--muted);border-bottom:1px solid var(--edge);}
.dt-legend-row {border-bottom:1px solid #e9eff3;}
.dt-legend-row:last-child {border-bottom:0;}
.dt-legend-name {display:flex;align-items:flex-start;gap:10px;font-size:15px;line-height:1.35;font-weight:700;color:var(--ink);overflow-wrap:anywhere;}
.dt-swatch {display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--accent);flex:0 0 10px;margin-top:4px;}
.dt-legend-num {font-size:16px;font-weight:700;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--ink);}
.dt-legend-pct {font-size:15px;font-weight:700;text-align:right;color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap;}
.dt-legend-head .dt-legend-pct,.dt-legend-head .dt-legend-num {font-size:12px;color:var(--muted);}
.dt-work-legend {display:flex;flex-direction:column;justify-content:center;gap:16px;margin-top:11px;}
.dt-work-item {border:1px solid var(--edge);border-radius:10px;padding:19px 18px;background:#fff;}
.dt-work-name {font-size:14px;font-weight:800;line-height:1.3;color:var(--ink);display:flex;align-items:flex-start;gap:9px;}
.dt-work-count {font-size:30px;letter-spacing:-.035em;font-weight:800;line-height:1.15;margin:8px 0;color:var(--ink);font-variant-numeric:tabular-nums;}
.dt-work-desc {font-size:14px;color:var(--muted);line-height:1.55;}
@media(max-width:1200px){.dt-kpis{grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;}.dt-kpi{padding:14px 13px;}.dt-kpi-value{font-size:29px;}.dt-kpi-label{font-size:12px;}}
@media(max-width:960px){.dt-kpis{grid-template-columns:repeat(2,minmax(0,1fr));}.dt-header{padding:24px;}}
@media(max-width:800px){
[data-testid="stMainBlockContainer"], .block-container {padding:65px 15px 30px;}
.dt-header{padding:20px;gap:16px;flex-wrap:wrap;}.dt-header-copy{flex-basis:100%;}.dt-logo-card{width:145px;height:79px;flex-basis:145px;}.dt-logo-card img{width:201px;}.dt-area{font-size:33px}.dt-title{font-size:17px;}
.dt-section{font-size:21px;}.dt-chart-title{font-size:18px;}
}
@media(max-width:900px){
[data-testid="stHorizontalBlock"]:has(.dt-legend),[data-testid="stHorizontalBlock"]:has(.dt-work-legend){flex-wrap:wrap!important;gap:10px!important;}
[data-testid="stHorizontalBlock"]:has(.dt-legend)>[data-testid="stColumn"],[data-testid="stHorizontalBlock"]:has(.dt-work-legend)>[data-testid="stColumn"]{flex:1 1 100%!important;min-width:0!important;width:100%!important;}
}
@media(max-width:440px){.dt-kpis{grid-template-columns:1fr}.dt-kpi-label{min-height:0}.dt-legend-row,.dt-legend-head{gap:7px;grid-template-columns:minmax(0,1fr) 54px 59px;}.dt-legend-name{font-size:12px;}}
</style>
'''

def num(v): return f'{int(v):,}'
def pct(v,total): return f'{100*int(v)/int(total):.2f}%' if total else '—'
def safe(s): return escape(str(s),quote=True)
def get_color(name): return DT_COLORS.get(name,'#64748b')
def display_state(name): return 'NO HAY PLANO DE REPLANTEOS' if name=='NO HAY PRP' else name

def header_html():
    logo=(Path(__file__).resolve().parent/'assets'/'pluz.webp').read_bytes()
    b64=b64encode(logo).decode('ascii')
    return ('<div class="dt-header"><div class="dt-header-copy"><div class="dt-area">DATOS TÉCNICOS</div>'
            '<div class="dt-title">MONITOREO Y CONTROL DE REPLANTEOS</div></div>'
            '<div class="dt-logo-card"><img alt="Logo Pluz" src="data:image/webp;base64,'+b64+'"></div></div>')

def chart_title(title,desc=''):
    return f'<div class="dt-chart-title">{safe(title)}</div>'

def state_cards_html(table):
    total=int(table['Cuenta de LCL Obras'].sum())
    cards=[f'<div class="dt-kpi dt-kpi-total"><div class="dt-kpi-label">TOTAL GENERAL · LCL OBRAS</div><div class="dt-kpi-value">{num(total)}</div></div>']
    for state,n in table[['Estado de dibujo DT','Cuenta de LCL Obras']].itertuples(index=False,name=None):
        cards.append(f'<div class="dt-kpi"><div class="dt-kpi-label">{safe(display_state(state))}</div><div class="dt-kpi-value">{num(n)}</div></div>')
    return '<div class="dt-kpis">'+''.join(cards)+'</div>'

def state_legend_html(labels,counts,colors):
    total=sum(counts)
    rows=['<div class="dt-legend-head"><span>Estado</span><span class="dt-legend-num">LCL</span><span class="dt-legend-pct">%</span></div>']
    for label,n,color in zip(labels,counts,colors):
        rows.append(f'<div class="dt-legend-row"><div class="dt-legend-name"><span class="dt-swatch" style="--accent:{color}"></span>{safe(label)}</div><div class="dt-legend-num">{num(n)}</div><div class="dt-legend-pct">{pct(n,total)}</div></div>')
    return '<div class="dt-legend">'+''.join(rows)+'</div>'

WORK_DESCRIPTIONS=[
    'Corresponden a los registros que no cuentan con una fecha de ejecución de la reforma.',
    'Corresponden a las obras que cuentan con una fecha de ejecución registrada, pero que aún no disponen de una fecha de disponibilidad del replanteo.'
]
def works_legend_html(labels,counts,colors):
    rows=[]
    for label,n,color,desc in zip(labels,counts,colors,WORK_DESCRIPTIONS):
        # Neutral cards; the small legend key still identifies the ring segment.
        rows.append(f'<div class="dt-work-item"><div class="dt-work-name"><span class="dt-swatch" style="--accent:{color}"></span>{safe(label)}</div><div class="dt-work-count">{num(n)}</div><div class="dt-work-desc">{safe(desc)}</div></div>')
    return '<div class="dt-work-legend">'+''.join(rows)+'</div>'

def wrap_label(v,width=42):
    return '<br>'.join(safe(x) for x in textwrap.wrap(str(v),width=width,break_long_words=True,break_on_hyphens=False)) or '—'

def bar_figure(labels,counts,colors,observation=True):
    labels=list(labels);counts=list(map(int,counts))
    wrapped=['<b>'+wrap_label(v,42)+'</b>' for v in labels]
    scale=max(counts,default=1)
    # Numeric y positions avoid merging two labels whose wrapped display coincides.
    indices=list(range(len(labels)))
    fig=go.Figure(go.Bar(x=counts,y=indices,orientation='h',
        marker=dict(color=list(colors),line=dict(width=0)),
        text=[f'<b>{num(v)}</b>' for v in counts],textposition='outside',
        textfont=dict(size=17,color=INK,family=FONT),customdata=[safe(l) for l in labels],
        hovertemplate='<b>%{customdata}</b><br>Cantidad: %{x:,}<extra></extra>',
        cliponaxis=False,showlegend=False,width=.47))
    max_lines=max((x.count('<br>')+1 for x in wrapped),default=1)
    slot=max(58,max_lines*19+22)
    height=max(335,len(labels)*slot+49)
    fig.update_layout(height=height,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10,r=32,t=12,b=18),font=dict(family=FONT,size=15,color=INK),
        hoverlabel=dict(font_size=14,font_family=FONT,bgcolor='#ffffff',font_color=INK),
        xaxis=dict(range=[0,max(1,scale)*1.21],showticklabels=False,showgrid=False,zeroline=False,fixedrange=True),
        yaxis=dict(range=[len(labels)-.5,-.5],tickmode='array',tickvals=indices,ticktext=wrapped,
                   tickfont=dict(size=15,color=INK),automargin=True,showgrid=False,zeroline=False,fixedrange=True,ticks='outside',ticklen=12,tickcolor='rgba(0,0,0,0)'))
    return fig

def sorted_distribution(labels,counts,colors):
    # Stable descending order; zero categories stay in the legend.
    ranked=sorted(zip(labels,counts,colors),key=lambda row:-int(row[1]))
    return tuple(list(col) for col in zip(*ranked)) if ranked else ([],[],[])

def donut_figure(labels,counts,colors,center_label='LCL OBRAS',height=365,percentages=False):
    labels=list(labels);counts=list(map(int,counts));total=sum(counts)
    present=[(l,n,c) for l,n,c in zip(labels,counts,colors) if n>0]
    # Percentages/counts for wide sectors only. Every value appears in the
    # adjacent, ordered legend, including zero values and tiny sectors.
    shown=[f'<b>{pct(n,total) if percentages else num(n)}</b>' if n/total>=.065 else '' for l,n,c in present] if total else []
    fig=go.Figure(go.Pie(labels=[safe(l) for l,n,c in present],values=[n for l,n,c in present],
        marker=dict(colors=[c for l,n,c in present],line=dict(width=1.5 if percentages else 2,color='#ffffff')),
        text=shown,textinfo='text',textposition='inside',insidetextorientation='horizontal',
        insidetextfont=dict(size=17 if percentages else 16,color='white',family=FONT),hole=.57 if percentages else .61,sort=False,
        rotation=90 if percentages else 0,
        direction='clockwise',showlegend=False,
        hovertemplate='<b>%{label}</b><br>Cantidad: %{value:,}<br>Participación: %{percent:.2%}<extra></extra>'))
    fig.update_layout(height=height,margin=dict(l=8,r=8,t=6,b=8),paper_bgcolor='rgba(0,0,0,0)',
        font=dict(size=15,family=FONT,color=INK),hoverlabel=dict(font_size=14,bgcolor='white',font_color=INK),
        uniformtext=dict(minsize=12,mode='hide'),
        annotations=[dict(text=f'<b>{num(total)}</b>',x=.5,y=.535,xref='paper',yref='paper',showarrow=False,font=dict(size=35 if percentages else 31,color=INK,family=FONT)),
                     dict(text=safe(center_label),x=.5,y=.42,xref='paper',yref='paper',showarrow=False,font=dict(size=12,color=MUTED,family=FONT))])
    return fig
