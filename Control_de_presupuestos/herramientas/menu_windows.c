/* Entrada gráfica de SEFEL: abre el selector sin iniciar servicios.
   Los EXE de servidor y cliente permanecen intactos.
   Utiliza exclusivamente Python GUI del entorno instalado; no usa shell. */
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <wchar.h>
#include <stdio.h>
#define CAP 32768
static wchar_t raiz[CAP], python[CAP], script[CAP], linea[CAP];

static int aviso(const wchar_t *mensaje) {
    MessageBoxW(NULL, mensaje, L"SEFEL", MB_OK | MB_ICONWARNING);
    return 1;
}

static BOOL archivo(const wchar_t *ruta) {
    DWORD atributos = GetFileAttributesW(ruta);
    return atributos != INVALID_FILE_ATTRIBUTES && !(atributos & FILE_ATTRIBUTE_DIRECTORY);
}

int WINAPI wWinMain(HINSTANCE h, HINSTANCE previo, PWSTR argumentos, int mostrar) {
    (void)h; (void)previo; (void)argumentos; (void)mostrar;
    DWORD n = GetModuleFileNameW(NULL, raiz, CAP);
    if (!n || n >= CAP) return aviso(L"No se pudo localizar SEFEL.");
    wchar_t *separador = wcsrchr(raiz, L'\\');
    if (!separador) return aviso(L"No se pudo localizar la carpeta de SEFEL.");
    if (separador == raiz + 2 && raiz[1] == L':') separador[1] = 0;
    else *separador = 0;
    int p = swprintf(python, CAP, L"%ls\\.venv\\Scripts\\pythonw.exe", raiz);
    int s = swprintf(script, CAP, L"%ls\\inicio_menu.py", raiz);
    if (p < 0 || p >= CAP || s < 0 || s >= CAP) return aviso(L"La ruta es demasiado larga.");
    if (!archivo(python)) return aviso(L"Complete primero la instalacion con Instalar.bat.");
    if (!archivo(script)) return aviso(L"Faltan archivos. Extraiga todo el ZIP de SEFEL.");
    int c = swprintf(linea, CAP, L"\"%ls\" \"%ls\"", python, script);
    if (c < 0 || c >= CAP) return aviso(L"La ruta es demasiado larga.");
    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof(si);
    if (!CreateProcessW(python, linea, NULL, NULL, FALSE, 0, NULL, raiz, &si, &pi))
        return aviso(L"No se pudo abrir el menu de SEFEL. Revise la instalacion.");
    CloseHandle(pi.hThread);
    DWORD espera = WaitForSingleObject(pi.hProcess, INFINITE), salida = 1;
    BOOL leida = espera == WAIT_OBJECT_0 && GetExitCodeProcess(pi.hProcess, &salida);
    CloseHandle(pi.hProcess);
    if (!leida || salida) return aviso(L"No se pudo completar la apertura del menu. Revise la instalacion.");
    return 0;
}
