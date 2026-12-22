import unittest
import pandas as pd
from obras_pendientes import pendientes_obras

class TestWorks(unittest.TestCase):
    def test_rules(self):
        data=pd.DataFrame({'exec':['','2027-01-01','2026-01-01','2026-12-22','2026-01-01','2026-01-01','fecha mala','2026-01-01','-'],
                           'rep':['','','','2027-01-01','2026-12-22','2026-03-01','','inválida','']})
        self.assertEqual(pendientes_obras(data,'exec','rep','2026-12-22'),([3,2],2))
    def test_excel_numeric_dates_and_future(self):
        data=pd.DataFrame({'exec':[46023,46023,None,'2026-12-23'],'rep':[None,46024,None,None]})
        self.assertEqual(pendientes_obras(data,'exec','rep','2026-12-22'),([2,1],0))
    def test_duplicate_rows_counted_like_pivot(self):
        data=pd.DataFrame({'exec':['2026-01-01','2026-01-01'],'rep':['','']})
        self.assertEqual(pendientes_obras(data,'exec','rep','2026-12-22'),([0,2],0))

    def test_prp_alias(self):
        from gestion_core import pivot_lcl
        d=pd.DataFrame({'state':['NO HAY PRP','NO HAY PLANO DE REPLANTEOS','No hay plano de replanteo'],'lcl':[1,2,3]})
        t,_,n,_=pivot_lcl(d,'state','lcl')
        self.assertEqual(n,3)
        self.assertEqual(int(t.loc[t['Estado de dibujo DT']=='NO HAY PRP','Cuenta de LCL Obras'].iloc[0]),3)
