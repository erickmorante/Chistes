"""
Encuentra los grifos (estaciones de servicio) más cercanos a tu ubicación.

Uso:
    python grifos_cercanos.py
        Detecta tu ubicación automáticamente por IP y busca grifos cercanos.

    python grifos_cercanos.py --lat -12.0464 --lon -77.0428
        Busca grifos cercanos a una latitud/longitud específica.

    python grifos_cercanos.py --radio 3000 --max 15
        Cambia el radio de búsqueda (metros) y el número de resultados.

Datos de grifos obtenidos de OpenStreetMap (Overpass API).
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
            }
        )

    grifos.sort(key=lambda g: g["distancia_m"])
    return grifos


def mostrar_resultados(grifos, max_resultados):
    if not grifos:
        print("No se encontraron grifos cercanos. Intenta aumentar el radio de búsqueda.")
        return

    print(f"\nGrifos más cercanos ({min(len(grifos), max_resultados)} de {len(grifos)} encontrados):\n")
    for i, grifo in enumerate(grifos[:max_resultados], start=1):
        distancia_km = grifo["distancia_m"] / 1000
        linea = f"{i}. {grifo['nombre']}"
        if grifo["marca"] and grifo["marca"] != grifo["nombre"]:
            linea += f" ({grifo['marca']})"
        linea += f" — {distancia_km:.2f} km"
        print(linea)
        if grifo["direccion"]:
            print(f"   Dirección: {grifo['direccion']}")
        print(f"   Coordenadas: {grifo['lat']:.5f}, {grifo['lon']:.5f}")
        print(f"   Mapa: https://www.openstreetmap.org/?mlat={grifo['lat']}&mlon={grifo['lon']}#map=18/{grifo['lat']}/{grifo['lon']}")
        print()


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

    mostrar_resultados(grifos, args.max_resultados)


if __name__ == "__main__":
    main()
