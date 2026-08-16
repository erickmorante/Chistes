"""
Encuentra los grifos (estaciones de servicio) más cercanos a tu ubicación.

Uso:
    python grifos_cercanos.py
        Detecta tu ubicación automáticamente por IP y busca grifos cercanos.

    python grifos_cercanos.py --lat -12.0464 --lon -77.0428
        Busca grifos cercanos a una latitud/longitud específica.

    python grifos_cercanos.py --radio 3000 --max 15
        Cambia el radio de búsqueda (metros) y el número de resultados.

    python grifos_cercanos.py --ordenar precio
        Ordena los grifos cercanos del más económico al más caro.

    python grifos_cercanos.py --ordenar precio --combustible diesel
        Ordena por precio de un combustible específico (ej. diesel, gnv, glp, 90, 95, 97).

Datos de grifos y precios obtenidos de OpenStreetMap (Overpass API).
Nota: los precios provienen de datos abiertos cargados por la comunidad de
OpenStreetMap, por lo que no todos los grifos los reportan y pueden estar
desactualizados.
"""

import argparse
import json
import math
import sys
import urllib.error
import urllib.parse
import urllib.request

IP_GEOLOCATION_URL = "https://ipapi.co/json/"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def obtener_ubicacion_por_ip():
    """Obtiene latitud/longitud aproximadas a partir de la IP pública."""
    with urllib.request.urlopen(IP_GEOLOCATION_URL, timeout=10) as respuesta:
        datos = json.loads(respuesta.read().decode())

    lat = datos.get("latitude")
    lon = datos.get("longitude")
    if lat is None or lon is None:
        raise RuntimeError("No se pudo determinar la ubicación por IP.")

    ciudad = datos.get("city", "")
    pais = datos.get("country_name", "")
    lugar = ", ".join(parte for parte in (ciudad, pais) if parte)
    return float(lat), float(lon), lugar


def distancia_haversine(lat1, lon1, lat2, lon2):
    """Distancia en metros entre dos coordenadas usando la fórmula de Haversine."""
    radio_tierra = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radio_tierra * c


def extraer_precios(etiquetas):
    """Extrae los precios de combustible reportados en las etiquetas de OSM.

    OpenStreetMap no tiene un esquema oficial para precios de combustible,
    pero algunos mapeadores usan claves como 'fuel:diesel:price' o
    'fuel:octane_95:price'. Se buscan todas las claves que contengan
    'price' (sin ser la moneda) y se emparejan con su etiqueta de moneda.
    """
    precios = {}
    for clave, valor in etiquetas.items():
        clave_lower = clave.lower()
        if "price" not in clave_lower or clave_lower.endswith(":currency"):
            continue
        try:
            precio = float(valor)
        except ValueError:
            continue

        moneda = etiquetas.get(f"{clave}:currency", "")
        etiqueta_combustible = (
            clave.replace("fuel:", "").replace(":price", "").replace("_", " ")
        )
        precios[etiqueta_combustible] = {"valor": precio, "moneda": moneda}

    return precios


def precio_relevante(precios, combustible):
    """Devuelve el precio más bajo entre los que coinciden con el combustible pedido."""
    if not precios:
        return None

    if combustible:
        coincidencias = {
            etiqueta: info
            for etiqueta, info in precios.items()
            if combustible.lower() in etiqueta.lower()
        }
        if not coincidencias:
            return None
        precios = coincidencias

    etiqueta_mas_barata = min(precios, key=lambda e: precios[e]["valor"])
    info = precios[etiqueta_mas_barata]
    return {"etiqueta": etiqueta_mas_barata, **info}


def buscar_grifos(lat, lon, radio_metros):
    """Consulta la Overpass API por grifos (amenity=fuel) dentro del radio dado."""
    consulta = f"""
    [out:json][timeout:25];
    (
      node["amenity"="fuel"](around:{radio_metros},{lat},{lon});
      way["amenity"="fuel"](around:{radio_metros},{lat},{lon});
    );
    out center tags;
    """
    datos_codificados = urllib.parse.urlencode({"data": consulta}).encode()
    peticion = urllib.request.Request(OVERPASS_URL, data=datos_codificados)

    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        resultado = json.loads(respuesta.read().decode())

    grifos = []
    for elemento in resultado.get("elements", []):
        if elemento["type"] == "node":
            elat, elon = elemento["lat"], elemento["lon"]
        else:
            centro = elemento.get("center")
            if not centro:
                continue
            elat, elon = centro["lat"], centro["lon"]

        etiquetas = elemento.get("tags", {})
        nombre = etiquetas.get("name", "Grifo sin nombre")
        marca = etiquetas.get("brand", "")
        direccion_partes = [
            etiquetas.get("addr:street", ""),
            etiquetas.get("addr:housenumber", ""),
        ]
        direccion = " ".join(p for p in direccion_partes if p)

        grifos.append(
            {
                "nombre": nombre,
                "marca": marca,
                "direccion": direccion,
                "lat": elat,
                "lon": elon,
                "distancia_m": distancia_haversine(lat, lon, elat, elon),
                "precios": extraer_precios(etiquetas),
            }
        )

    grifos.sort(key=lambda g: g["distancia_m"])
    return grifos


def mostrar_resultados(grifos, max_resultados, ordenar_por_precio, combustible):
    if not grifos:
        print("No se encontraron grifos cercanos. Intenta aumentar el radio de búsqueda.")
        return

    criterio = "más económicos" if ordenar_por_precio else "más cercanos"
    print(f"\nGrifos {criterio} ({min(len(grifos), max_resultados)} de {len(grifos)} encontrados):\n")

    hay_mas_economico_marcado = False
    for i, grifo in enumerate(grifos[:max_resultados], start=1):
        distancia_km = grifo["distancia_m"] / 1000
        linea = f"{i}. {grifo['nombre']}"
        if grifo["marca"] and grifo["marca"] != grifo["nombre"]:
            linea += f" ({grifo['marca']})"
        linea += f" — {distancia_km:.2f} km"
        print(linea)
        if grifo["direccion"]:
            print(f"   Dirección: {grifo['direccion']}")

        relevante = precio_relevante(grifo["precios"], combustible)
        if relevante:
            texto_precio = f"   Precio {relevante['etiqueta']}: {relevante['valor']:.2f}"
            if relevante["moneda"]:
                texto_precio += f" {relevante['moneda']}"
            if ordenar_por_precio and not hay_mas_economico_marcado:
                texto_precio += "  💰 (el más económico)"
                hay_mas_economico_marcado = True
            print(texto_precio)
        elif combustible:
            print(f"   Sin dato de precio de '{combustible}' en OpenStreetMap.")

        print(f"   Coordenadas: {grifo['lat']:.5f}, {grifo['lon']:.5f}")
        print(f"   Mapa: https://www.openstreetmap.org/?mlat={grifo['lat']}&mlon={grifo['lon']}#map=18/{grifo['lat']}/{grifo['lon']}")
        print()

    if ordenar_por_precio and not hay_mas_economico_marcado:
        print(
            "Ningún grifo cercano tiene datos de precio en OpenStreetMap; "
            "se muestran solo ordenados por distancia.\n"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Encuentra los grifos más cercanos a tu ubicación."
    )
    parser.add_argument("--lat", type=float, help="Latitud de tu ubicación.")
    parser.add_argument("--lon", type=float, help="Longitud de tu ubicación.")
    parser.add_argument(
        "--radio", type=int, default=5000, help="Radio de búsqueda en metros (por defecto 5000)."
    )
    parser.add_argument(
        "--max", type=int, default=10, dest="max_resultados",
        help="Número máximo de grifos a mostrar (por defecto 10)."
    )
    parser.add_argument(
        "--ordenar", choices=["distancia", "precio"], default="distancia",
        help="Ordenar resultados por distancia (por defecto) o por precio (más económico primero)."
    )
    parser.add_argument(
        "--combustible", default=None,
        help="Filtra el precio a un tipo de combustible (ej. diesel, gnv, glp, 90, 95, 97)."
    )
    args = parser.parse_args()

    if args.lat is not None and args.lon is not None:
        lat, lon = args.lat, args.lon
        print(f"Buscando grifos cerca de ({lat}, {lon})...")
    else:
        try:
            lat, lon, lugar = obtener_ubicacion_por_ip()
        except (urllib.error.URLError, RuntimeError, TimeoutError) as error:
            print(f"Error al obtener tu ubicación automáticamente: {error}")
            print("Puedes indicar tu ubicación manualmente con --lat y --lon.")
            sys.exit(1)
        texto_lugar = f" ({lugar})" if lugar else ""
        print(f"Ubicación detectada{texto_lugar}: {lat}, {lon}")

    try:
        grifos = buscar_grifos(lat, lon, args.radio)
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"Error al consultar los grifos cercanos: {error}")
        sys.exit(1)

    ordenar_por_precio = args.ordenar == "precio"
    if ordenar_por_precio:
        def clave_precio(grifo):
            relevante = precio_relevante(grifo["precios"], args.combustible)
            return (relevante is None, relevante["valor"] if relevante else 0)

        grifos.sort(key=clave_precio)

    mostrar_resultados(grifos, args.max_resultados, ordenar_por_precio, args.combustible)


if __name__ == "__main__":
    main()
