"""Utilidades compartidas por los tests de los scripts del proyecto.

Los scripts viven en carpetas con guiones (por ejemplo, .agents/skills/calcular-plazos/scripts/), que no
son paquetes importables: se cargan por ruta de archivo.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / ".agents" / "scripts"))


def load_script(relative_path, module_name):
    """Importa un script del proyecto por su ruta relativa a la raíz y lo devuelve como módulo."""
    script_path = PROJECT_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def require_modules(*names):
    """Con el Python base conservar los controles que no requieren el entorno del proyecto."""
    missing = [name for name in names if importlib.util.find_spec(name) is None]
    if missing:
        raise unittest.SkipTest("Ejecutar con .venv para probar " + ", ".join(missing))
