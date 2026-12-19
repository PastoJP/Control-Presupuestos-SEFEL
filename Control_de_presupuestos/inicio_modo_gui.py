"""Punto de entrada de cada ventana; el menú espera hasta que ésta finalice."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Ventanas de SEFEL")
    parser.add_argument("modo", choices=("servidor", "cliente", "red", "respaldos"))
    modo = parser.parse_args().modo
    if modo == "respaldos":
        from respaldos_gui import main as respaldos
        respaldos()
    else:
        from sesion_gui import main as sesion
        sesion(ROOT, modo)


if __name__ == "__main__":
    main()
