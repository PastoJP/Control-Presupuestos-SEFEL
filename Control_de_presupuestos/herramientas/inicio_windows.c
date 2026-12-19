/* SEFEL 3.1.6 - entradas de consola de Windows.
 *
 * Sustituyen los BAT de servidor y cliente sin cambiar Python, sus permisos,
 * los certificados, los servicios ni la ubicación de los datos.
 * No ejecutan comandos de shell. Mantienen el proceso y la consola hasta
 * que termina el mismo script Python de la revisión Inicio local simple.
 */
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#ifndef MODO_SERVIDOR
#error "Defina MODO_SERVIDOR=1 para Servidor.exe o 0 para Abrir_SEFEL.exe"
#endif
#define CAP 32768
static wchar_t raiz[CAP], python[CAP], script[CAP], linea[CAP];

/* El padre permanece vivo durante Ctrl+C. Python recibe la misma señal
   en la consola compartida y conserva su cierre ordenado original.
   No se genera otra señal ni se mata ningún proceso. */
static BOOL WINAPI esperar_cierre(DWORD evento) {
    return evento == CTRL_C_EVENT || evento == CTRL_BREAK_EVENT;
}

static int archivo(const wchar_t *ruta) {
    DWORD a = GetFileAttributesW(ruta);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

static int aviso(const wchar_t *mensaje) {
    fwprintf(stderr, L"%ls\n", mensaje);
    fflush(stderr);
    MessageBoxW(NULL, mensaje, L"SEFEL", MB_OK | MB_ICONWARNING);
    return 1;
}

static int error_windows(const wchar_t *mensaje, DWORD codigo) {
    wchar_t detalle[512];
    int n = swprintf(detalle, 512, L"%ls\nCodigo de Windows: %lu.", mensaje,
                     (unsigned long)codigo);
    return aviso(n < 0 || n >= 512 ? mensaje : detalle);
}

int wmain(int argc, wchar_t **argv) {
    const wchar_t *nombre_script = L"inicio_local.py";
    const wchar_t *argumento = MODO_SERVIDOR ? L"servidor" : L"cliente";
    SetConsoleTitleW(MODO_SERVIDOR ? L"SEFEL - Servidor local"
                                   : L"SEFEL - Inicio de sesion");

    /* Solo se admiten los mismos modos de uso de los BAT anteriores. */
    if (argc == 2 && !MODO_SERVIDOR && _wcsicmp(argv[1], L"opciones") == 0) {
        nombre_script = L"inicio_sefel.py";
        argumento = L"--opciones";
    } else if (argc != 1) {
        return aviso(MODO_SERVIDOR ? L"Uso: Servidor.exe"
                                   : L"Uso: Abrir_SEFEL.exe [opciones]");
    }

    /* Directorio del ejecutable, no directorio de trabajo del usuario.
       Soporta ubicaciones con espacios y caracteres Unicode. */
    DWORD n = GetModuleFileNameW(NULL, raiz, CAP);
    if (!n || n >= CAP) {
        return aviso(L"No se pudo localizar la carpeta de SEFEL.");
    }
    wchar_t *separador = wcsrchr(raiz, L'\\');
    if (separador == NULL) {
        return aviso(L"No se pudo localizar la carpeta de SEFEL.");
    }
    /* Conservar la barra si el directorio es la raíz de una unidad. */
    if (separador == raiz + 2 && raiz[1] == L':')
        separador[1] = 0;
    else
        *separador = 0;

    int p = swprintf(python, CAP, L"%ls\\.venv\\Scripts\\python.exe", raiz);
    int s = swprintf(script, CAP, L"%ls\\%ls", raiz, nombre_script);
    if (p < 0 || p >= CAP || s < 0 || s >= CAP)
        return aviso(L"La ruta de SEFEL es demasiado larga.");
    if (!archivo(python))
        return aviso(L"Primero ejecute Instalar.bat y complete la instalacion.");
    if (!archivo(script))
        return aviso(L"Faltan archivos de SEFEL. Extraiga el ZIP completo.");

    /* CreateProcess recibe la ruta exacta del intérprete y argumentos fijos.
       No se busca otro Python en PATH ni se usa un intérprete de comandos.
       Las comillas conservan los espacios y caracteres de las rutas. */
    int c = swprintf(linea, CAP, L"\"%ls\" \"%ls\" %ls", python, script, argumento);
    if (c < 0 || c >= CAP)
        return aviso(L"La ruta de inicio de SEFEL es demasiado larga.");

    if (!SetConsoleCtrlHandler(esperar_cierre, TRUE))
        return error_windows(L"No se pudo preparar el cierre por Ctrl+C.", GetLastError());

    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof(si);
    /* Sin creación de consolas adicionales ni ocultación de procesos. */
    if (!CreateProcessW(python, linea, NULL, NULL, FALSE, 0, NULL, raiz, &si, &pi)) {
        DWORD error = GetLastError();
        SetConsoleCtrlHandler(esperar_cierre, FALSE);
        return error_windows(L"No se pudo iniciar Python. Revise la instalacion y los registros.", error);
    }
    CloseHandle(pi.hThread);
    DWORD espera = WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD error_espera = espera == WAIT_FAILED ? GetLastError() : ERROR_GEN_FAILURE;
    DWORD salida = 1;
    BOOL leida = espera == WAIT_OBJECT_0 && GetExitCodeProcess(pi.hProcess, &salida);
    DWORD error_salida = !leida && espera == WAIT_OBJECT_0 ? GetLastError() : error_espera;
    CloseHandle(pi.hProcess);
    SetConsoleCtrlHandler(esperar_cierre, FALSE);
    if (!leida)
        return error_windows(L"No se pudo confirmar el resultado de SEFEL.", error_salida);
    if (salida != 0) {
        MessageBoxW(NULL, L"No se pudo completar el inicio. Revise el mensaje de la consola y los registros.",
                    L"SEFEL", MB_OK | MB_ICONWARNING);
    }
    /* Conservar exactamente el código de salida de Python. */
    return (int)salida;
}
