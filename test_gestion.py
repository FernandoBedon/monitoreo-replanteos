import unittest
import pandas as pd
from gestion_core import *
from core import count_states,status_label,suggested

class TestGestion(unittest.TestCase):
    def test_seven(self):
        expected=['Actualizado','Desestimado','En ejecución de obra','En proceso','No hay PRP','Observado','Planos identificados']
        self.assertEqual([suggested(status_label(s)) for s in DT_ESTADOS],expected)
        self.assertNotEqual(suggested('en proceso'),suggested('pendiente'))
    def test_screenshot_pivot(self):
        pairs=[('ACTUALIZADO',15692),('DESESTIMADO',524),('EN EJECUCION DE OBRA',2108),('EN PROCESO',156),('NO HAY PRP',1900),('OBSERVADO',97),('PLANOS IDENTIFICADOS',395)]
        values=[x for state,n in pairs for x in [state]*n]
        r=pd.DataFrame({'estado':values+['OBSERVADO'], 'LCL':['LCL-1']*20872+[''], 'proy':['P1']*20872+['P2']})
        t,variants,total,_=pivot_lcl(r,'estado','LCL','proy')
        self.assertEqual(total,20872)
        self.assertEqual(t['Cuenta de LCL Obras'].sum(),20872)
        self.assertEqual(t['Cuenta de LCL Obras'].tolist(),[15692,524,2108,156,1900,97,395])
        self.assertEqual(len(variants[variants['Estado agrupado']=='EN PROCESO']),1)
        _,_,filtered,_=pivot_lcl(r,'estado','LCL','proy',['P2'])
        self.assertEqual(filtered,0)
    def test_project_obs(self):
        raw=pd.DataFrame({'ID':['P1','p1','P2','P3','P3'],'estado':['EN PROCESO',' en proceso ','OBSERVADO','NO HAY PRP','DESISTIDO'],'obs':['Falta plano; Falta foto','falta plano','Falta plano','','']})
        z=attach_gestion(raw,'ID','estado','obs',split=True)
        self.assertEqual(len(z),3)
        self.assertEqual(z.loc[0,'Estado gestión'],'En proceso')
        self.assertEqual(z.loc[2,'Estado gestión'],MULTIPLES)
        self.assertEqual(z.loc[0,'_tipos'],('Falta foto','Falta plano'))
        t=obs_summary(z)
        self.assertEqual(t.loc[t['Tipo de observación']=='Falta plano','Casos'].iloc[0],2)
        self.assertEqual(t.Casos.sum(),3)
        self.assertEqual(state_summary(z).Casos.sum(),3)
    def test_default_no_split(self):
        z=obs_parts('Plano, conexión')
        self.assertEqual(z,('plano, conexion',))
        self.assertEqual(obs_parts('Plano, conexión',True,True),('plano','conexion'))
        self.assertEqual(obs_parts('SIN OBSERVACIONES'),())
    def test_no_state_no_obs(self):
        raw=pd.DataFrame({'ID':['','']})
        self.assertTrue(attach_gestion(raw,'ID').empty)
if __name__=='__main__': unittest.main()
