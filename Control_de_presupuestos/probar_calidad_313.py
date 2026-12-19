"""Comprobaciones de la revisión final. Siempre se usa una BD temporal."""
import os, tempfile, unittest, struct, shutil
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock
from probar_estabilidad import BaseTemporal
from sefel import database as db, validaciones as v, cotizaciones, proyecto_guiado as pg, cliente_api as api
from sefel.presentacion import numero_entrada
from sefel.interfaz_profesional import clave_orden
import instalador

class Entradas(unittest.TestCase):
    def test_nombres_estructurados(self):
        for campo in ("Obra","Cliente","Unidad","Categoría","Nombre","Partida"):
            for valor in ("1234","!!!","  ","💩"):
                with self.subTest(campo=campo,valor=valor),self.assertRaises(v.ErrorValidacion):v.texto(valor,campo)
        self.assertEqual(v.texto(" Hormigón   H25 ","Obra"),"Hormigón H25")
        self.assertEqual(v.texto("m²","Unidad"),"m²")
        self.assertEqual(v.texto("%","Unidad"),"%")
    def test_contactos(self):
        for k,datos in {
            "rut_cliente":("0-0","12..345.678-5","12.345.678-0"),
            "correo_cliente":("a..b@dominio..cl","a@-dominio.cl","a@dominio","@empresa.cl"),
            "telefono_cliente":("((((12345678","111111111","abc","12")
        }.items():
            for dato in datos:
                with self.subTest(campo=k,dato=dato),self.assertRaises(v.ErrorValidacion):v.contacto(k,dato)
        self.assertEqual(v.contacto("rut_cliente","12345678-5"),"12.345.678-5")
        self.assertEqual(v.contacto("correo_cliente","a.b+obra@EMPRESA.CL"),"a.b+obra@empresa.cl")
        self.assertEqual(v.contacto("telefono_cliente","+56 9 1234 5678"),"+56 9 1234 5678")
        self.assertEqual(v.contacto("correo_cliente",""),"")
    def test_monto_chileno(self):
        self.assertEqual(numero_entrada("1.000","Monto",True),1000)
        self.assertEqual(numero_entrada("1.200,25","Monto",True),1200.25)
        self.assertEqual(numero_entrada("1.25","Cantidad",True),1.25)
        for dato in ("1e3","1,234.56","0,001","NaN","-1","0"):
            with self.subTest(dato=dato),self.assertRaises(v.ErrorValidacion):numero_entrada(dato,"Monto",True)
    def test_fechas(self):
        self.assertEqual(v.fecha_gasto("29-02-2024"),"29-02-2024")
        for fecha in ("31-02-2024","29-02-2025","01-01-1999",(date.today()+timedelta(days=1)).strftime("%d-%m-%Y")):
            with self.assertRaises(v.ErrorValidacion):v.fecha_gasto(fecha)
    def test_orden_fecha(self):
        self.assertLess(clave_orden("31-01-2026"),clave_orden("01-02-2026"))
    def test_resultado_limitado(self):
        with self.assertRaises(v.ErrorValidacion):v.resultado_monetario(10**16)

class Integridad(BaseTemporal):
    def hoy(self):return date.today().strftime("%d-%m-%Y")
    def test_comparacion_no_separa_mayusculas(self):
        obra=db.agregar_obra("Obra calidad","")
        db.agregar_presupuesto(obra,"Hormigonado",100000)
        db.agregar_gasto(obra,"hormigonado","Material",30000,self.hoy())
        self.assertEqual(db.obtener_resumen_partidas_obra(obra),[("Hormigonado",100000,30000)])
    def test_vinculo_partida_de_otra_obra(self):
        o=db.agregar_obra("Obra propia","");otra=db.agregar_obra("Obra ajena","")
        with db.obtener_conexion() as c:
            pid=c.execute("INSERT INTO partidas(codigo,nombre,unidad) VALUES('QA-313','Canalización','m')").lastrowid
            c.execute("INSERT INTO presupuestos(obra_id,partida,monto,partida_id,codigo_partida) VALUES(?,?,?,?,?)",(o,"Canalización",100,pid,"QA-313"))
        with self.assertRaises(v.ErrorValidacion):db.agregar_gasto(otra,"Canalización","Material",10,self.hoy(),pid)
        db.agregar_gasto(o,"Descripción alterada","Material",10,self.hoy(),pid)
        self.assertEqual(db.obtener_resumen_partidas_obra(o),[("Canalización",100,10)])
    def test_gasto_fuera_presupuesto(self):
        o=db.agregar_obra("Obra extra","")
        db.agregar_gasto(o,"Transporte adicional","Viaje",50,self.hoy())
        self.assertEqual(db.obtener_resumen_partidas_obra(o),[("Transporte adicional",0,50)])
    def test_gasto_concurrente(self):
        o=db.agregar_obra("Obra edición","");g=db.agregar_gasto(o,"Instalación","Cable",120,self.hoy())
        self.assertTrue(db.actualizar_gasto(g,o,"Instalación","Nuevo",130,self.hoy(),revision_esperada=0))
        with self.assertRaises(v.ErrorValidacion):db.actualizar_gasto(g,o,"Instalación","Antiguo",140,self.hoy(),revision_esperada=0)
        self.assertEqual(db.obtener_total_gastos_obra(o),130)
    def test_comprobante_reintento(self):
        o=db.agregar_obra("Obra comprobante","",solicitud_id="a"*32)
        self.assertEqual(db.agregar_obra("Obra comprobante","",solicitud_id="a"*32),o)
        g=db.agregar_gasto(o,"Instalación","Recurso",120,self.hoy(),solicitud_id="b"*32)
        self.assertEqual(db.agregar_gasto(o,"Instalación","Recurso",120,self.hoy(),solicitud_id="b"*32),g)
        self.assertEqual(db.obtener_total_gastos_obra(o),120)
        with self.assertRaises(v.ErrorValidacion):db.agregar_gasto(o,"Instalación","Recurso",121,self.hoy(),solicitud_id="b"*32)
    def datos(self):
        return dict(obra="Obra calidad",cliente="Cliente",gg=12,utilidad=15,partidas=[dict(nombre="Instalación",unidad="m",cantidad=2,recursos=[dict(nombre="Cable",categoria="Material",unidad="m",precio=100,cantidad=3)])])
    def test_proyecto_reintento(self):
        antes=self.cantidad_obras()
        a=pg.crear_proyecto_guiado(self.datos(),solicitud_id="c"*32)
        b=pg.crear_proyecto_guiado(self.datos(),solicitud_id="c"*32)
        self.assertEqual(a,b);self.assertEqual(self.cantidad_obras(),antes+1)
    def test_vigencia(self):
        r=pg.crear_proyecto_guiado(self.datos())
        cid=r["cotizacion"];cotizaciones.cambiar_estado_cotizacion(cid,"Emitido")
        with db.obtener_conexion() as c:c.execute("UPDATE cotizaciones SET fecha=? WHERE id=?",((date.today()-timedelta(days=30)).isoformat(),cid))
        with self.assertRaisesRegex(ValueError,"vencida"):cotizaciones.cambiar_estado_cotizacion(cid,"Aprobado",r["obra"])
        self.assertEqual(db.obtener_total_presupuesto_obra(r["obra"]),0)
        cotizaciones.cambiar_estado_cotizacion(cid,"Aprobado",r["obra"],True)
        self.assertEqual(db.obtener_total_presupuesto_obra(r["obra"]),600)
    def test_total_excesivo_revierte_proyecto(self):
        datos=self.datos();datos["partidas"][0]["cantidad"]=10**9;datos["partidas"][0]["recursos"][0]["precio"]=10**12
        antes=self.cantidad_obras()
        with self.assertRaises(v.ErrorValidacion):pg.crear_proyecto_guiado(datos)
        self.assertEqual(self.cantidad_obras(),antes)

class Distribucion(unittest.TestCase):
    def test_sin_lanzadores_retirados(self):
        """La distribución admite el instalador y las tres entradas EXE actuales y excluye los lanzadores retirados."""
        raiz=Path(__file__).parent
        entradas = {p.name.casefold() for p in raiz.iterdir() if p.is_file()
                    and p.suffix.lower() in {".exe", ".bat", ".ps1", ".iss", ".cmd"}}
        self.assertEqual(entradas, {"instalar.bat", "sefel.exe", "servidor.exe", "abrir_sefel.exe"})

    def test_instalador_verifica_y_no_toca_bd(self):
        """Comprueba la instalación simulada sin alterar una base existente."""
        with tempfile.TemporaryDirectory() as carpeta:
            r=Path(carpeta)
            (r/"requirements-windows.lock").write_text("")
            (r/"lanzador.py").touch()
            (r/"verificar_instalacion.py").touch()
            bd=r/"servidor.db";bd.write_bytes(b"datos")
            py=r/".venv"/"Scripts"/"python.exe";py.parent.mkdir(parents=True);py.touch()
            pasos=[]
            with patch.object(instalador,"ROOT",r),patch.object(instalador,"PYTHON",py),patch.object(instalador.subprocess,"run") as ejecutar:
                instalador.instalar(lambda n,m:pasos.append(n))
            self.assertEqual(pasos[-1],100);self.assertEqual(bd.read_bytes(),b"datos")
            comandos=[llamada.args[0] for llamada in ejecutar.call_args_list]
            self.assertTrue(any("check" in cmd for cmd in comandos))
            self.assertTrue(any("--require-hashes" in cmd and "--only-binary=:all:" in cmd for cmd in comandos))
if __name__=="__main__":unittest.main(verbosity=2)
