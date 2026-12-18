"""Regresiones del selector nativo, sincronización y exportación de SEFEL 3.1.2."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from openpyxl import load_workbook
from sefel import interfaz_profesional as interfaz, sincronizacion, reportes_view, cliente_api as api


class selectores(unittest.TestCase):
    def test_captura_nativa_sin_objeto_python(self):
        # Reproduce el caso de una lista Tcl sin representación en Tkinter.
        ventana = Mock(spec=tk.Misc)
        ventana.tk = Mock()
        ventana._w = "."
        ventana.tk.call.return_value = ".!combobox.popdown"
        ventana.grab_current.side_effect = KeyError("popdown")
        self.assertTrue(interfaz.hay_modal(ventana))
        ventana.grab_current.assert_not_called()
        ventana.tk.call.assert_called_once_with("grab","current",".")

    def test_recorrido_omite_hijo_tcl(self):
        ventana = Mock(spec=tk.Misc)
        ventana.tk = Mock()
        ventana._w = "."
        hijo = Mock()
        ventana.tk.call.return_value = (".!frame",".!combobox.popdown")
        ventana.tk.splitlist.return_value = (".!frame",".!combobox.popdown")
        ventana.nametowidget.side_effect = [hijo, KeyError("popdown")]
        self.assertEqual(interfaz.hijos_python(ventana),[hijo])

    def test_se_difiere_recarga_y_se_reanuda_tras_cerrar_selector(self):
        ventana=MagicMock()
        ventana.title.return_value="SEFEL"
        ventana.winfo_children.return_value=[MagicMock()]
        cola=[]
        ventana.after.side_effect=lambda ms, fn: cola.append(fn) or len(cola)
        vista=SimpleNamespace(ventana=ventana)
        actualizar=MagicMock()
        with patch.object(sincronizacion.threading,"Thread",side_effect=lambda target,daemon:SimpleNamespace(start=target)), \
             patch.object(api,"solicitud",return_value={"resultado":"revision"}), \
             patch.object(interfaz,"hay_modal",side_effect=[True,False]):
            sincronizacion.iniciar(vista,actualizar)
            cola.pop(0)()
            cola.pop(0)()
            actualizar.assert_not_called()
            cola.pop(0)()
            actualizar.assert_called_once()

    def test_error_en_recarga_no_detiene_sincronizacion(self):
        ventana=MagicMock()
        ventana.title.return_value="SEFEL"
        ventana.winfo_children.return_value=[MagicMock()]
        ventana.grab_current.return_value=None
        cola=[]
        ventana.after.side_effect=lambda ms,fn:cola.append(fn) or len(cola)
        vista=SimpleNamespace(ventana=ventana)
        actualizar=MagicMock(side_effect=[KeyError("simulado"),None])
        with patch.object(sincronizacion.threading,"Thread",side_effect=lambda target,daemon:SimpleNamespace(start=target)), \
             patch.object(api,"solicitud",return_value={"resultado":"revision"}), \
             self.assertLogs("sefel.cliente",level="ERROR"):
            sincronizacion.iniciar(vista,actualizar)
            cola.pop(0)()
            cola.pop(0)()
            self.assertIn("Actualización pendiente",ventana.title.call_args.args[0])
            cola.pop(0)()
            self.assertEqual(actualizar.call_count,2)


class exportacion(unittest.TestCase):
    def setUp(self):
        self.vista=reportes_view.ReportesView.__new__(reportes_view.ReportesView)
        self.vista.ventana=Mock()
        self.vista.formato=Mock()
        self.vista.formato.get.return_value="Excel"

    def test_excel_desde_la_vista(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=Path(carpeta)/"recursos.xlsx"
            with patch.object(api,"obtener_recursos",return_value=[(1,"REC-1","Cable","Material","m",100,1)]), \
                 patch.object(reportes_view.filedialog,"asksaveasfilename",return_value=str(ruta)) as dialogo, \
                 patch.object(reportes_view.messagebox,"showinfo") as aviso:
                self.vista.exportar_recursos()
                aviso.assert_called_once()
                self.assertEqual(dialogo.call_args.kwargs["defaultextension"],".xlsx")
                libro=load_workbook(ruta)
                self.assertEqual(libro.active["B4"].value,"Cable")
                libro.close()

    def test_cinco_reportes_excel_generan_archivos_validos(self):
        # Los datos mock mantienen la forma real de la respuesta de la API;
        # se prueban los escritores reales y la selección de formato de la vista.
        recurso=(1,"REC-1","Cable","Material","m",150,1)
        partida=(2,"PAR-1","Instalación","Descripción","un",1)
        apu=(1,1,"REC-1","Cable","Material","m",2,150,300,1)
        cot=(3,"Cliente","Obra","2026-12-18",7,12,15,19,"Emitido")
        detalle=(1,2,"PAR-1","Instalación","un",2,300,600)
        datos={"cotizacion":cot,"detalles":[detalle],"totales":{"total":600}}
        with tempfile.TemporaryDirectory() as carpeta, \
             patch.object(api,"obtener_recursos",return_value=[recurso]), \
             patch.object(api,"obtener_partidas",return_value=[partida]), \
             patch.object(api,"obtener_detalle_apu",return_value=[apu]), \
             patch.object(api,"obtener_cotizaciones",return_value=[cot]), \
             patch.object(api,"obtener_cotizacion_completa",return_value=datos), \
             patch.object(api,"obtener_totales_cotizacion",return_value={"total":600}), \
             patch.object(reportes_view.messagebox,"showinfo") as aviso:
            for funcion,args in (
                (reportes_view.reporte_recursos,()),
                (reportes_view.reporte_apu,(2,"Instalación")),
                (reportes_view.reporte_partidas,()),
                (reportes_view.reporte_presupuesto_detallado,(3,)),
                (reportes_view.reporte_resumen_presupuestos,()),
            ):
                ruta=Path(carpeta)/(funcion.__name__+".xlsx")
                with self.subTest(reporte=funcion.__name__), \
                     patch.object(reportes_view.filedialog,"asksaveasfilename",return_value=str(ruta)):
                    self.vista.guardar_reporte("reporte.pdf",funcion,*args)
                    libro=load_workbook(ruta)
                    self.assertGreaterEqual(libro.active.max_row,4)
                    libro.close()
            self.assertEqual(aviso.call_count,5)

    def test_cancelar_no_exporta(self):
        with patch.object(reportes_view.filedialog,"asksaveasfilename",return_value=""), \
             patch.object(api,"obtener_recursos") as consulta, \
             patch.object(reportes_view.messagebox,"showinfo") as aviso:
            self.vista.exportar_recursos()
            consulta.assert_not_called()
            aviso.assert_not_called()

    def test_archivo_en_uso_mensaje_especifico(self):
        with patch.object(reportes_view.filedialog,"asksaveasfilename",return_value="recursos.xlsx"), \
             patch("sefel.reportes_excel.reporte_recursos",side_effect=PermissionError), \
             patch.object(reportes_view.messagebox,"showerror") as aviso:
            self.vista.exportar_recursos()
            self.assertIn("Cierre el archivo",aviso.call_args.args[1])

if __name__ == "__main__":
    unittest.main(verbosity=2)
