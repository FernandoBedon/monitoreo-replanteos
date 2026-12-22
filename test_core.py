import unittest,tempfile,json,io
from pathlib import Path
import pandas as pd
from core import *

class TestCore(unittest.TestCase):
    def sample(self):
        raw=pd.DataFrame({'ODM':['lcl - 63000832','LCL-63000832','ODM-800002473, OT-123','OT-123; ODM-800002473','OT-123, ODM-800008176',None], 'Estado':['Pendiente','Actualizado','Observado','Pendiente','Pendiente','Actualizado'],'Ingreso':['01/11/2026']*6,'Fecha':['01/12/2026','03/12/2026','02/12/2026','01/12/2026','01/12/2026','01/12/2026']})
        mp={s:suggested(s) for s in raw.Estado.map(status_label).unique()}
        return prepare(raw,'ODM','Estado','Ingreso','Fecha',mapping=mp)
    def test_group(self):
        d,a,r=self.sample(); self.assertEqual(len(d),3); self.assertEqual(a['duplicados'],2); self.assertEqual(a['sin_odm'],1); self.assertEqual(a['conflictos'],2); self.assertEqual(unique_orders(d),4); self.assertEqual(d.iloc[0].Estado,'Actualizado'); self.assertEqual(count_states(d).sum(),3)
    def test_months(self):
        d,_,_=self.sample(); self.assertEqual(monthly(d,'Ingreso').iloc[0]['Mes'],'2026-11'); self.assertEqual(monthly(d,'Actualización').iloc[0]['Total'],3)
    def test_export(self):
        d,_,_=self.sample(); buf=export_xlsx({'Casos':d}); self.assertEqual(len(pd.read_excel(io.BytesIO(buf))),3)
    def test_history(self):
        d,_,_=self.sample()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'h.sqlite'; config=json.dumps({'id':'ODM','mapping':{'pendiente':'Pendiente'}})
            self.assertEqual(save_snapshot(p,'s',config,d),1); self.assertIsNone(save_snapshot(p,'s',config,d)); d.loc[0,'Estado']='Observado'; new=json.dumps({'id':'ODM','mapping':{'observado':'Observado'}}); self.assertEqual(save_snapshot(p,'s',new,d),2); h,c=history(p,'s'); self.assertEqual(len(h),2); self.assertEqual(len(c),1); self.assertEqual(c.iloc[0]['Después'],'Observado')
            with self.assertRaises(ValueError): save_snapshot(p,'s',json.dumps({'id':'ODM','mapping':{'pendiente':'Observado'}}),d)
    def test_unknown(self):
        self.assertEqual(suggested('en validacion'),'Sin clasificar'); self.assertEqual(codes('ODM - 100, ODM-100'),('ODM-100',)); self.assertEqual(codes('LCL-100, ODM-100'),('LCL-100','ODM-100'))
if __name__=='__main__': unittest.main()
