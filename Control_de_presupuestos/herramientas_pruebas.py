"""Acceso de diagnóstico: no modifica la base central."""
import unittest
if __name__=="__main__":
    pruebas=unittest.defaultTestLoader.loadTestsFromNames(["probar_detalles","probar_estabilidad","probar_actualizacion","probar_validaciones","probar_api","probar_final","probar_interfaz_312","probar_calidad_313","probar_navegacion_314","probar_distribucion_315","probar_instalador_316","probar_arranque_revision","probar_instalador_bat","probar_conexion_inicio","probar_permisos_exactos","probar_arranque_directo","probar_inicio_local","probar_transicion","probar_menu_inicio","probar_respaldo_sin_base","probar_sesion_gui","probar_respaldos_gui"])
    resultado=unittest.TextTestRunner(verbosity=2).run(pruebas)
    input("\nPulse Enter para cerrar…")
    raise SystemExit(0 if resultado.wasSuccessful() else 1)
