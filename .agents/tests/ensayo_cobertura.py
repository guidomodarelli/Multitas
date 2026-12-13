"""Corre las pruebas de cobertura territorial sobre el ZIP descomprimido, sin el repositorio."""
import json
import sys
import unittest

# Pruebas de herramientas de mantenimiento que no se distribuyen en el ZIP.
SOLO_REPOSITORIO = {
    "test_registro_generado_desde_fuentes_sinteticas",
    "test_prioridad_cubre_cada_organo_sin_habilitar_una_sola_vez",
    "test_matriz_publicada_coincide_con_la_generada",
}


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def main():
    loaded = unittest.defaultTestLoader.discover(".agents/tests", pattern="test_cobertura.py")
    tests = [test for test in flatten(loaded) if test._testMethodName not in SOLO_REPOSITORIO]
    result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(tests))
    summary = {
        "pruebas": result.testsRun,
        "fallas": len(result.failures),
        "errores": len(result.errors),
        "omitidas_por_ser_del_repositorio": sorted(SOLO_REPOSITORIO),
        "python": sys.version.split()[0],
        "plataforma": sys.platform,
    }
    print("RESULTADO " + json.dumps(summary, ensure_ascii=False))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
