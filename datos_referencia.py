"""Cifras consolidadas proporcionadas por el usuario en sus capturas.

No se deducen registros individuales, identificadores, proyectos, fechas
ni coincidencias entre indicadores a partir de estos totales.
"""
import pandas as pd

ESTADO_CANTIDADES = (
    ('ACTUALIZADO', 15692),
    ('DESESTIMADO', 524),
    ('EN EJECUCION DE OBRA', 2108),
    ('EN PROCESO', 165),
    ('NO HAY PRP', 1891),
    ('OBSERVADO', 97),
    ('PLANOS IDENTIFICADOS', 395),
)
OBSERVACION_CANTIDADES = (
    ('FALTA CODIGO DE POSTES', 47),
    ('INCONSISTENCIA DE INFORMACION', 19),
    ('SUPEDITADO', 14),
    ('FALTA PLANO DE REPLANTEO', 13),
    ('FALTA HEQ', 3),
    ('PLANOS INCOMPLETOS', 1),
)
OBRAS_CANTIDADES = (7266, 2003)

def tabla_estados():
    return pd.DataFrame(ESTADO_CANTIDADES, columns=['Estado de dibujo DT','Cuenta de LCL Obras'])

def tabla_observaciones():
    return pd.DataFrame(OBSERVACION_CANTIDADES, columns=['Tipo de observación','Casos'])

def conteo_obras():
    return list(OBRAS_CANTIDADES)
