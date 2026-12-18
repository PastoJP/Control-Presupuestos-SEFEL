"""Regresión de detalles de uso: SQLite temporal y controles Tk simulados."""
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from probar_estabilidad import BaseTemporal
from sefel import database as db, cotizaciones, proyecto_guiado, cliente_api, validaciones
from sefel.presentacion import coincide_busqueda, numero_entrada, moneda_cl
from sefel import expenses_view, main_view, compare_view, budget_view, cotizaciones_view, asistente_view, sincronizacion


class Datos(BaseTemporal):
    def test_busqueda_tildes_codigo_unidad_y_comodines_literales(self):
        db.agregar_recurso("AUTO", "Hormigón de prueba", "Material", "m³", 100)
        db.agregar_partida("AUTO", "Instalación eléctrica", "Canalización", "ml")
        recurso = next(r for r in db.obtener_recursos() if r[2] == "Hormigón de prueba")
        partida = next(p for p in db.obtener_partidas() if p[2] == "Instalación eléctrica")
        self.assertIn(recurso, db.buscar_recursos("  HORMIGON   de prueba "))
        self.assertIn(recurso, db.buscar_recursos(recurso[1].lower()))
        self.assertIn(recurso, db.buscar_recursos("m3"))
        self.assertIn(partida, db.buscar_partidas("INSTALACION"))
        self.assertIn(partida, db.buscar_partidas("canalizacion"))
        self.assertNotIn(recurso, db.buscar_recursos("%"))
        self.assertNotIn(partida, db.buscar_partidas("_"))

    def test_gasto_con_decimales_y_obras_homonimas(self):
        primera = db.agregar_obra("Misma obra", "")
        segunda = db.agregar_obra("Misma obra", "")
        db.agregar_gasto(segunda, "Instalación", "Material", 321.75, "17-12-2026")
        registro = next(g for g in db.obtener_gastos() if g[6] == segunda)
        self.assertEqual(registro[4], 321.75)
        self.assertTrue(db.actualizar_gasto(registro[0], registro[6], registro[2],
                                         "Material editado", registro[4], registro[5]))
        self.assertEqual(db.obtener_total_gastos_obra(segunda), 321.75)
        self.assertEqual(db.obtener_total_gastos_obra(primera), 0)
        self.assertFalse(db.actualizar_gasto(999999, segunda, "Instalación", "Material",
                                            10, "17-12-2026"))

    def test_gastos_invalidos_rechazados_por_servidor_y_base(self):
        obra = db.agregar_obra("Gasto inválido", "")
        for monto in (0, -1, "NaN", "Infinity", True):
            args = [obra, "A", "B", monto, "17-12-2026"]
            with self.subTest(monto=monto):
                with self.assertRaises(validaciones.ErrorValidacion):
                    validaciones.argumentos(db.agregar_gasto, args, {})
                with self.assertRaises(validaciones.ErrorValidacion):
                    db.agregar_gasto(*args)
        self.assertEqual(db.obtener_total_gastos_obra(obra), 0)

    def proyecto(self):
        return proyecto_guiado.crear_proyecto_guiado(dict(
            obra="Obra para probar", cliente="Cliente", gg=12.5, utilidad=15,
            partidas=[dict(nombre="Instalación", unidad="m2", cantidad=2,
                           recursos=[dict(nombre="Recurso", categoria="Material",
                                          unidad="kg", precio=100.25, cantidad=3)])]))

    def test_presupuesto_no_guarda_costos_distintos_a_confirmados(self):
        resultado = self.proyecto()
        partida_id = cotizaciones.obtener_detalle_cotizacion(resultado["cotizacion"])[0][1]
        vigente = next(p[4] for p in db.obtener_partidas_presupuestables() if p[0] == partida_id)
        with self.assertRaisesRegex(validaciones.ErrorValidacion, "cambió"):
            db.agregar_presupuesto_apu(resultado["obra"], partida_id, 2, vigente-1)
        self.assertEqual(db.obtener_total_presupuesto_obra(resultado["obra"]), 0)
        self.assertTrue(db.agregar_presupuesto_apu(resultado["obra"], partida_id, 2, vigente))
        self.assertEqual(db.obtener_total_presupuesto_obra(resultado["obra"]), vigente*2)

    def test_cotizacion_completa_conserva_calculos_existentes(self):
        resultado = self.proyecto()
        identificador = resultado["cotizacion"]
        conjunto = cotizaciones.obtener_cotizacion_completa(identificador)
        self.assertEqual(conjunto["cotizacion"], next(c for c in cotizaciones.obtener_cotizaciones()
                                                       if c[0] == identificador))
        self.assertEqual(conjunto["detalles"], cotizaciones.obtener_detalle_cotizacion(identificador))
        self.assertEqual(conjunto["totales"], cotizaciones.obtener_totales_cotizacion(identificador))
        self.assertEqual(conjunto["totales"]["costo_directo"], 601.50)
        with self.assertRaisesRegex(ValueError, "no existe"):
            cotizaciones.obtener_cotizacion_completa(999999)


class Interfaz(unittest.TestCase):
    def test_decimal_y_peso_chileno(self):
        self.assertEqual(numero_entrada(" 12,5 ", "Cantidad", True), 12.5)
        self.assertEqual(numero_entrada("12.5", "Cantidad", True), 12.5)
        self.assertEqual(moneda_cl(1234.5), "$ 1.234,50")
        self.assertTrue(coincide_busqueda("  CONEXION ", "Conexión"))
        for invalido in ("1.234,5", "NaN", "-1", "0"):
            with self.assertRaises(validaciones.ErrorValidacion):
                numero_entrada(invalido, "Cantidad", True)

    def test_edicion_gasto_usa_id_y_monto_original(self):
        vista = expenses_view.ExpensesView.__new__(expenses_view.ExpensesView)
        vista.rol = "administrador"
        vista.obras = [(5,"Misma obra",""),(7,"Misma obra","")]
        vista.tabla = MagicMock()
        vista.tabla.selection.return_value = ("99",)
        vista.ids_gastos = {"99": 99}
        vista.datos_gastos = {99:(99,"Misma obra","Partida","Concepto",123.75,"17-12-2026",7)}
        for nombre in ("combo_obra","entrada_partida","entrada_concepto","entrada_monto",
                       "entrada_fecha","titulo_formulario","boton_guardar","boton_cancelar"):
            setattr(vista, nombre, MagicMock())
        vista.editar_gasto_seleccionado()
        vista.combo_obra.current.assert_called_once_with(1)
        vista.entrada_monto.insert.assert_called_once_with(0,"123.75")
        self.assertEqual(vista.gasto_editando_id,99)

    def test_fecha_gasto_es_del_dia(self):
        vista = expenses_view.ExpensesView.__new__(expenses_view.ExpensesView)
        for nombre in ("combo_obra","entrada_partida","entrada_concepto","entrada_monto","entrada_fecha"):
            setattr(vista, nombre, MagicMock())
        vista.limpiar_formulario()
        vista.entrada_fecha.insert.assert_called_once_with(0, expenses_view.datetime.now().strftime("%d-%m-%Y"))

    def test_guardado_gasto_fallido_no_limpia_formulario(self):
        vista = expenses_view.ExpensesView.__new__(expenses_view.ExpensesView)
        vista.rol = "administrador"
        vista.gasto_editando_id = None
        vista.obtener_datos_formulario = MagicMock(return_value=(1,"A","B",123,"17-12-2026"))
        vista.limpiar_formulario = MagicMock()
        with patch.object(expenses_view, "agregar_gasto", side_effect=cliente_api.ErrorAPI("Sin conexión")), \
             patch.object(expenses_view.messagebox, "showerror") as error:
            vista.guardar_gasto()
        error.assert_called_once()
        vista.limpiar_formulario.assert_not_called()

    def test_obras_no_se_borran_al_fallar_consulta(self):
        vista = main_view.MainView.__new__(main_view.MainView)
        vista.tabla = MagicMock()
        vista._actualizando_automaticamente = True
        with patch.object(main_view, "obtener_resumen_costos", side_effect=cliente_api.ErrorAPI("Sin conexión")):
            self.assertFalse(vista.cargar_obras())
        vista.tabla.delete.assert_not_called()
        self.assertTrue(vista._actualizacion_pendiente)

    def test_busqueda_obra_codigo_y_una_consulta(self):
        vista = main_view.MainView.__new__(main_view.MainView)
        vista.tabla = MagicMock()
        vista.tabla.selection.return_value = ()
        vista.tabla.get_children.return_value = ()
        vista.mensaje_obras = MagicMock()
        with patch.object(main_view, "obtener_resumen_costos",
                          return_value=[(1,"Obra",100,20),(2,"Obra",300,70)]) as consulta:
            self.assertTrue(vista.cargar_obras("obr-000002"))
        consulta.assert_called_once()
        vista.tabla.insert.assert_called_once_with("", "end", iid="2",
                                                      values=("Obra","$ 300,00","$ 70,00","OBR-000002"))

    def test_filtro_sin_obras_limpia_detalle(self):
        vista = compare_view.CompareView.__new__(compare_view.CompareView)
        vista.tabla = MagicMock()
        vista.tabla.selection.return_value = ()
        vista.tabla.get_children.return_value = ()
        vista.ids_obras = {}
        vista.obra_seleccionada = None
        vista.tabla_detalle = MagicMock()
        vista.tabla_detalle.get_children.return_value = ("detalle",)
        vista.titulo_detalle, vista.label_totales = MagicMock(), MagicMock()
        with patch.object(compare_view, "obtener_resumen_costos", return_value=[(1,"Obra",10,2)]):
            self.assertTrue(vista.cargar_comparacion("No encontrado"))
        vista.tabla_detalle.delete.assert_called_once_with("detalle")
        self.assertIsNone(vista.obra_detalle_id)

    def test_actualizar_selector_preserva_id_aunque_cambie_nombre(self):
        combo = MagicMock()
        combo.current.return_value = 1
        budget_view.BudgetView.conservar_selector(combo, [(1,"Otra"),(2,"Anterior")],
                                                 [(2,"Nuevo"),(3,"Tercero")], lambda x:x[1])
        self.assertEqual(combo.current.call_args.args,(0,))
        combo.set.assert_not_called()

    def test_asistente_pide_correccion_decimal_y_permanece_abierto(self):
        vista = asistente_view.Asistente.__new__(asistente_view.Asistente)
        vista.w = MagicMock()
        with patch.object(asistente_view.simpledialog, "askstring", side_effect=["abc","2,5"]), \
             patch.object(asistente_view.messagebox, "showerror") as error:
            self.assertEqual(vista.preguntar_numero("Cantidad", positivo=True),2.5)
        error.assert_called_once()

    def test_cotizacion_fallida_no_deja_detalle_anterior(self):
        vista = cotizaciones_view.CotizacionesView.__new__(cotizaciones_view.CotizacionesView)
        vista.cotizacion_id = 2
        vista.detalle_cotizacion_id = 1
        vista.tabla_detalle, vista.resumen = MagicMock(), MagicMock()
        vista.tabla_detalle.get_children.return_value = ("partida",)
        vista.detalles = {"partida":("dato",)}
        vista._actualizando_automaticamente = True
        with patch.object(cliente_api, "obtener_cotizacion_completa", side_effect=cliente_api.ErrorAPI("Sin conexión")):
            self.assertFalse(vista.cargar_detalle())
        vista.tabla_detalle.delete.assert_called_once_with("partida")
        self.assertEqual(vista.detalles, {})


    def test_sincronizacion_inicial_y_reintento_de_fallo_parcial(self):
        ventana = MagicMock()
        ventana.title.return_value = "SEFEL"
        ancla = MagicMock()
        ventana.winfo_children.return_value = [ancla]
        ventana.grab_current.return_value = None
        pendientes = []
        ventana.after.side_effect = lambda ms, callback: pendientes.append(callback) or len(pendientes)
        vista = SimpleNamespace(ventana=ventana)
        actualizar = MagicMock(side_effect=[False, True])
        clase_hilo = lambda target, daemon: SimpleNamespace(start=target)
        with patch.object(sincronizacion.threading, "Thread", side_effect=clase_hilo), \
             patch.object(cliente_api, "solicitud", return_value={"resultado":"misma-revision"}):
            sincronizacion.iniciar(vista, actualizar)
            pendientes.pop(0)()  # Primera consulta.
            pendientes.pop(0)()  # Primera actualización falla, pero sigue activa.
            self.assertEqual(actualizar.call_count, 1)
            self.assertIn("Actualización pendiente", ventana.title.call_args.args[0])
            pendientes.pop(0)()  # La misma revisión se vuelve a intentar.
            self.assertEqual(actualizar.call_count, 2)
            self.assertEqual(ventana.title.call_args.args, ("SEFEL",))
            pendientes.pop(0)()  # Sin cambios: no hace una tercera recarga.
            self.assertEqual(actualizar.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
