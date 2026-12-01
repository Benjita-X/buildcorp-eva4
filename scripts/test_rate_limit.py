#!/usr/bin/env python3
"""
Prueba de rate limiting (throttling) contra Amazon API Gateway.

Uso:
    python scripts/test_rate_limit.py https://TU_API_ID.execute-api.us-east-1.amazonaws.com/api/health/
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import sys
import time
import urllib.error
import urllib.request


def hacer_peticion(idx: int, url: str) -> tuple[int, int, float]:
    inicio = time.perf_counter()
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            codigo = resp.status
    except urllib.error.HTTPError as exc:
        codigo = exc.code
    except Exception:
        codigo = 0
    duracion_ms = (time.perf_counter() - inicio) * 1000
    return idx, codigo, duracion_ms


def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/test_rate_limit.py <URL_ENDPOINT_API_GATEWAY> [cantidad=15]")
        sys.exit(1)

    url = sys.argv[1].strip()
    total = int(sys.argv[2]) if len(sys.argv) >= 3 else 15

    print(f"Enviando {total} solicitudes concurrentes a: {url}\n")
    with ThreadPoolExecutor(max_workers=total) as pool:
        resultados = list(pool.map(lambda i: hacer_peticion(i, url), range(1, total + 1)))

    conteo = Counter()
    print(f"{'#':>3} | {'HTTP':>6} | {'Tiempo (ms)':>11} | Resultado")
    print("-" * 48)
    for idx, codigo, ms in resultados:
        conteo[codigo] += 1
        etiqueta = "OK" if codigo == 200 else ("THROTTLED (Rate Limit)" if codigo == 429 else "OTRO")
        print(f"{idx:>3} | {codigo:>6} | {ms:>11.1f} | {etiqueta}")

    print("\nResumen por código HTTP:")
    for codigo, cantidad in sorted(conteo.items()):
        print(f"  HTTP {codigo}: {cantidad} solicitud(es)")


if __name__ == "__main__":
    main()
