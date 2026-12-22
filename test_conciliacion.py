import unittest
import pandas as pd
from obras_pendientes import obra_masks, pendientes_obras
from conciliacion import reconcile,audit_detail,tipo_default

class TestReconcilia(unittest.TestCase):
    def setUp(self):
        self.df=pd.DataFrame({
          'LCL':['A','A','B','C','D','E','F','G'],
          '_dt_state':['OBSERVADO','NO HAY PRP','OBSERVADO','ACTUALIZADO','OBSERVADO','OBSERVADO','NO HAY PRP','DESESTIMADO'],
          'exec':['01/01/2026','01/01/2026','01/01/2026','01/01/2026','','fecha mala','01/01/2026','01/01/2026'],
          'rep':['','','01/02/2026','','','','',''],
          'obs':['FALTA PLANO DE REPLANTEO','Falta plano de replanteo','Falta plano de replanteo','S/D','Falta plano de replanteo','Falta plano de replanteo','Otro;FALTA PLANO DE REPLANTEO','Otro']},index=[1,3,4,6,9,11,12,18])
        self.m=obra_masks(self.df,'exec','rep','2026-12-22')
    def test_scope_and_overlap(self):
        self.assertEqual(pendientes_obras(self.df,'exec','rep','2026-12-22'),([1,5],1))
        n,st,a=reconcile(self.df,self.m,'obs','falta plano de replanteo',True,True,False)
        self.assertEqual((n['pendientes'],n['tipo_seleccion'],n['coinciden'],n['pendientes_fuera_tipo'],n['tipo_fuera_pendientes']),(5,4,1,4,3))
        self.assertEqual(st.iloc[-1]['Ejecutadas sin replanteo'],5)
        self.assertEqual(st.iloc[-1]['Coinciden con selección de observaciones'],1)
        self.assertEqual(a.loc[6,'Revisión sugerida'],'Verificar estado DT y fechas')
        self.assertEqual(a.loc[11,'Clasificación por fechas'],'Fecha inválida')
        detail=audit_detail(self.df,a,'LCL','_dt_state','exec','rep',obs='obs',compare=True)
        self.assertEqual(len(detail),8)
        self.assertEqual(list(detail['LCL Obras']).count('A'),2)
    def test_all_states_and_sep(self):
        n,st,_=reconcile(self.df,self.m,'obs','falta plano de replanteo',False,True,False)
        self.assertEqual((n['tipo_seleccion'],n['coinciden']),(6,3))
        self.assertEqual(st.iloc[-1]['Pendientes con tipo registrado (todos los estados)'],3)
        n2,_,_=reconcile(self.df,self.m,'obs','falta plano de replanteo',False,False,False)
        self.assertEqual(n2['coinciden'],2)
    def test_no_type(self):
        _,st,a=reconcile(self.df,self.m)
        self.assertEqual(len(st.columns),2)
        self.assertEqual(len(audit_detail(self.df,a,'LCL','_dt_state','exec','rep')),5)
        self.assertEqual(tipo_default({'falta plano de replanteo':'FALTA PLANO DE REPLANTEO'}),'falta plano de replanteo')
        self.assertIsNone(tipo_default({'otra':'Otra'}))

if __name__=='__main__': unittest.main()
