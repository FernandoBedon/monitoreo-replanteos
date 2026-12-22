import unittest
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
from visual import *
from gestion_core import DT_ESTADOS,pivot_lcl
from obras_pendientes import OBRA_LABELS,OBRA_COLORS
from datos_referencia import tabla_estados,tabla_observaciones,conteo_obras
import json

class TestVisual(unittest.TestCase):
    def test_cards_and_colors(self):
        t=tabla_estados()
        total=int(t['Cuenta de LCL Obras'].sum())
        self.assertEqual(total,20872)
        self.assertEqual(t['Cuenta de LCL Obras'].tolist(),[15692,524,2108,165,1891,97,395])
        self.assertEqual(get_color('PLANOS IDENTIFICADOS'),'#db2777')
        self.assertEqual(get_color('ACTUALIZADO'),'#16a36c')
        html=state_cards_html(t)
        self.assertEqual(html.count('class="dt-kpi"'),7)
        self.assertEqual(html.count('class="dt-kpi dt-kpi-total"'),1)
        self.assertIn('NO HAY PLANO DE REPLANTEOS',html)
        self.assertNotIn('%',html)
        self.assertNotIn('--accent:',html)
        self.assertNotIn('dt-dot',html)
        self.assertIn('20,872',html)
        self.assertNotIn('ACTUALIZADOS',html)
        self.assertIn('DATOS TÉCNICOS',header_html())
        self.assertIn('MONITOREO Y CONTROL DE REPLANTEOS',header_html())
        self.assertNotIn('OPERACIONES',header_html())
        self.assertIn('alt="Logo Pluz"',header_html())
        self.assertIn('data:image/webp;base64,',header_html())
        labels=[display_state(l) for l in t['Estado de dibujo DT']]
        values=t['Cuenta de LCL Obras'].tolist()
        colors=[get_color(x) for x in t['Estado de dibujo DT']]
        sorted_labels,sorted_values,sorted_colors=sorted_distribution(labels,values,colors)
        self.assertEqual(sorted_values,sorted(values,reverse=True))
        self.assertEqual(sorted_labels[:3],['ACTUALIZADO','EN EJECUCION DE OBRA','NO HAY PLANO DE REPLANTEOS'])
        self.assertEqual(sorted_colors[2],get_color('NO HAY PRP'))
        ring=donut_figure(sorted_labels,sorted_values,sorted_colors,height=422,percentages=True)
        self.assertEqual(sum(ring.data[0].values),20872)
        self.assertEqual(list(ring.data[0].values),sorted_values)
        self.assertEqual(ring.data[0].rotation,90)
        self.assertIn('<b>75.18%</b>',ring.data[0].text)
        self.assertEqual(ring.data[0].textposition,'inside')
        legend=state_legend_html(labels,values,colors)
        self.assertEqual(legend.count('class="dt-legend-row"'),7)
        self.assertIn('0.46%',legend)
        self.assertIn('1.89%',legend)
        self.assertIn('395',legend)
        self.assertIn('NO HAY PLANO DE REPLANTEOS',legend)
        bar=bar_figure(['Falta código de postes','Inconsistencia de información','Tipo extenso de observación con descripción adicional que debe verse completo'],[47,19,1],OBS_COLORS[:3])
        self.assertEqual(bar.data[0].orientation,'h')
        self.assertEqual(list(bar.data[0].x),[47,19,1])
        self.assertGreaterEqual(bar.layout.height,335)
        works=works_legend_html(OBRA_LABELS,[7266,2003],OBRA_COLORS)
        self.assertIn('7,266',works);self.assertIn('2,003',works)
        self.assertIn('Corresponden a los registros que no cuentan con una fecha de ejecución de la reforma.',works)
        self.assertIn('Corresponden a las obras que cuentan con una fecha de ejecución registrada, pero que aún no disponen de una fecha de disponibilidad del replanteo.',works)
        self.assertNotIn('El cálculo también considera pendientes las fechas futuras',works)
        self.assertNotIn('%',works)
        self.assertNotIn('dt-work-item" style=',works)

    def test_reference_dashboard(self):
        at=AppTest.from_file(str(Path(__file__).with_name('dashboard_odm.py')),default_timeout=60).run()
        self.assertEqual(len(at.exception),0,[e.message for e in at.exception])
        self.assertEqual(len(at.get('plotly_chart')),3)
        state=at.dataframe[0].value
        self.assertEqual(state.iloc[-1]['Cuenta de LCL Obras'],20872)
        self.assertEqual(state.columns.tolist(),['Estado de dibujo DT','Cuenta de LCL Obras','Participación (%)'])
        self.assertEqual(state['Cuenta de LCL Obras'].tolist(),[15692,524,2108,165,1891,97,395,20872])
        self.assertEqual(state.iloc[-1]['Participación (%)'],100.0)
        self.assertEqual(len(at.dataframe),1)
        plots=[json.loads(p.proto.spec) for p in at.get('plotly_chart')]
        self.assertEqual(plots[0]['data'][0]['values'],[15692,2108,1891,524,395,165,97])
        self.assertEqual(plots[1]['data'][0]['x'],[47,19,14,13,3,1])
        self.assertEqual(plots[2]['data'][0]['values'],[7266,2003])
        self.assertEqual(sum(plots[2]['data'][0]['values']),9269)
        self.assertFalse(any('Datos de demostración' in m.value or 'ficticios' in m.value for m in at.markdown))
        self.assertEqual(at.selectbox[0].value,'Todos los proyectos')
        self.assertTrue(at.selectbox[0].proto.disabled)
        next(r for r in at.radio if r.label=='Registros a analizar')
        at.toggle[0].set_value(False).run()
        self.assertEqual(len(at.get('plotly_chart')),2)
        at.toggle[0].set_value(True).run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(len(at.get('plotly_chart')),3)
        next(r for r in at.radio if r.label=='Fuente de datos').set_value('Cargar Excel / CSV').run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(len(at.get('plotly_chart')),0)
        self.assertEqual(len(at.get('file_uploader')),1)

    def test_excel_upload_and_project_filter(self):
        at=AppTest.from_file(str(Path(__file__).with_name('dashboard_odm.py')),default_timeout=60).run()
        next(r for r in at.radio if r.label=='Fuente de datos').set_value('Cargar Excel / CSV').run()
        uploader=at.get('file_uploader')[0]
        if not hasattr(uploader,'upload'):
            self.skipTest('La versión de Streamlit no permite simular archivos en AppTest.')
        import io
        df=pd.DataFrame({
            'Proyecto/PTO':['A','A','B','B'],
            'LCL Obras':['LCL-01','LCL-02','LCL-03','LCL-04'],
            'Estado de dibujo DT':['NO HAY PRP','OBSERVADO','ACTUALIZADO','EN EJECUCION DE OBRA'],
            'Tipos de observación':['','FALTA PLANO DE REPLANTEO','',''],
            'Fecha de ejecución de la reforma':['2020-01-01','2020-01-01','2020-01-01',''],
            'Fecha de replanteo disponible':['','','2020-02-01','']})
        buf=io.BytesIO()
        df.to_excel(buf,index=False)
        uploader.upload('prueba.xlsx',buf.getvalue(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet').run()
        self.assertEqual(len(at.exception),0,[e.message for e in at.exception])
        self.assertEqual(len(at.get('plotly_chart')),3)
        state=at.dataframe[0].value
        self.assertEqual(int(state.iloc[-1]['Cuenta de LCL Obras']),4)
        plots=[json.loads(p.proto.spec) for p in at.get('plotly_chart')]
        self.assertEqual(plots[2]['data'][0]['values'],[1,2])
        next(m for m in at.multiselect if m.label=='Proyecto/PTO').set_value(['A']).run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(int(at.dataframe[0].value.iloc[-1]['Cuenta de LCL Obras']),2)
        self.assertEqual(json.loads(at.get('plotly_chart')[2].proto.spec)['data'][0]['values'],[2])
        next(r for r in at.radio if r.label=='Fuente de datos').set_value('Datos de referencia').run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(int(at.dataframe[0].value.iloc[-1]['Cuenta de LCL Obras']),20872)

if __name__=='__main__': unittest.main()
