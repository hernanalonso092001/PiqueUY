# Motor de Inteligencia Artificial y Vision de PiqueUY (Listo para usuarios finales / Play Store)
# - Ningun usuario tiene que ingresar API Keys.
# - Si el desarrollador configura PROXY_URL (Cloudflare Worker / backend propio), usa Gemini Vision en la nube.
# - Si no hay servidor configurado o el pescador esta sin senal en el rio, usa el Clasificador Local + Experto Offline.

import base64
import json
import os
import urllib.request
import urllib.error

from uruguay_data import FISH_SPECIES

# Opcional para produccion (Play Store): URL de tu proxy propio (ver carpeta backend_proxy/worker.js)
# Ejemplo: "https://piqueuy-ai.tu-usuario.workers.dev"
PROXY_URL = ""

# Opcional: secreto inyectado solo en compilacion privada (nunca subido a GitHub)
try:
    from app_secrets import GEMINI_API_KEY as _BUILD_API_KEY
except Exception:
    _BUILD_API_KEY = ""


class BaqueanoAIEngine:
    def __init__(self, api_key=""):
        self.api_key = (api_key or _BUILD_API_KEY or "").strip()
        self.proxy_url = (PROXY_URL or "").strip().rstrip("/")

    def _call_cloud_text(self, prompt: str):
        # 1) Preferir proxy seguro del desarrollador (recomendado para Play Store)
        if self.proxy_url:
            req = urllib.request.Request(
                f"{self.proxy_url}/coach",
                data=json.dumps({"prompt": prompt}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=14) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("text"):
                    return data["text"]

        # 2) O clave inyectada en compilacion privada
        if self.api_key:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={self.api_key}"
            )
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"]
        return None

    def _call_cloud_vision(self, b64_img: str, mime: str, prompt: str):
        if self.proxy_url:
            req = urllib.request.Request(
                f"{self.proxy_url}/identify",
                data=json.dumps({"image_b64": b64_img, "mime_type": mime, "prompt": prompt}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("text"):
                    return data["text"]

        if self.api_key:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={self.api_key}"
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"inline_data": {"mime_type": mime, "data": b64_img}},
                            {"text": prompt},
                        ]
                    }
                ]
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"]
        return None

    def ask_tactical_coach(self, question: str, spot: dict) -> str:
        q = (question or "").lower().strip()

        if self.proxy_url or self.api_key:
            try:
                prompt = (
                    f"Eres 'El Baqueano', guia profesional de pesca en Uruguay en la app Android PiqueUY.\n"
                    f"Spot actual: {spot['name']} ({spot['department']}).\n"
                    f"Fish Score: {spot['fish_score']}/100 ({spot['score_label']}).\n"
                    f"Clima: Aire {spot['temp_air']}C, Agua {spot['temp_water']}C, "
                    f"Presion {spot['pressure_hpa']} hPa ({spot['pressure_trend']}), "
                    f"Viento {spot['wind_dir']} a {spot['wind_kmh']} km/h.\n"
                    f"Marea/Rio: {spot['tide_state']}.\n"
                    f"Responde en maximo 5 puntos concretos con medidas de nylon/multifilamento, anzuelos, plomo y carnada.\n"
                    f"Pregunta del pescador: {question}"
                )
                ans = self._call_cloud_text(prompt)
                if ans:
                    return ans
            except Exception:
                pass

        # MOTOR EXPERTO OFFLINE (Funciona al instante y sin senal 4G)
        if "corvina negra" in q or "cangrejo" in q or "santa luc" in q:
            return (
                f"TACTICA CORVINA NEGRA - {spot['name'].upper()}\n"
                f"- Pozo y Marea: Busca los veriles de 6 a 10m en el repunte de pleamar ({spot['next_high']}).\n"
                f"- Linea: Madre 0.80mm, brazolada corta 45cm en 0.70mm, anzuelo forjado 8/0 o 9/0.\n"
                f"- Encarne: Cangrejo caviche vivo sin pinzas; levantale un lateral del caparazon y atalo con hilo elastico.\n"
                f"- Talla Minima DINARA: 50 cm."
            )

        if "tararira" in q or "tornasol" in q or "rana" in q:
            return (
                f"TACTICA TARARIRA TORNASOL - {spot['name'].upper()}\n"
                f"- Alerta DINARA: Del 1 Nov al 31 Ene rige Veda Reproductiva (solo Captura y Devolucion).\n"
                f"- Senuelos Hoy: Con agua a {spot['temp_water']}C usa paseantes (Walk the Dog) y ranas anti-enganche rozando palos.\n"
                f"- Equipo: Cana rapida 14-25 lb, multifilamento 35 lb, lider fluorocarbono 0.70mm o cable de acero y anzuelos sin rebaba."
            )

        if "dorado" in q or "salto" in q or "morena" in q:
            return (
                f"TACTICA DORADO - RIO URUGUAY\n"
                f"- Condicion: Agua en {spot['temp_water']}C y represa moviendo caudal.\n"
                f"- Artificiales: Crankbaits de media agua color cardenal o amarillo/negro golpeando la piedra mora.\n"
                f"- Carnada: Morena viva con anzuelo circular 8/0 y lider de acero de 50 lb al garete.\n"
                f"- Regla CARU: Devolucion obligatoria en zona de seguridad; minimo 65 cm fuera de reserva."
            )

        if "pejerrey" in q or "boya" in q:
            return (
                f"TACTICA PEJERREY - FLECHA DE PLATA\n"
                f"- Aparejo: 3 boyas cometa o chupetona con puntero cargado; brazoladas de 25, 40 y 55 cm en 0.24mm.\n"
                f"- Anzuelo y Carnada: Akita Kitsune 2/0 con mojarra o filet del propio pejerrey tenido de amarillo.\n"
                f"- Secreto: Arma calle de ceba con aceite de pescado y pan rallado."
            )

        return (
            f"PARTE TACTICO - {spot['name'].upper()}\n"
            f"- Fish Score Actual: {spot['fish_score']}/100 ({spot['score_label']})\n"
            f"- Barometro y Viento: {spot['pressure_hpa']} hPa ({spot['pressure_trend']}) | {spot['wind_dir']} {spot['wind_kmh']} km/h\n"
            f"- Carnadas N1 Hoy: {spot['top_baits']}\n"
            f"- Ventana Solunar Mayor: {spot['solunar_major']}\n"
            f"- Reporte de costa: {spot['field_report']}"
        )

    def _offline_match_species(self, image_path: str, spot: dict):
        """
        Clasificador local sin internet basado en zona GPS + especies activas del pesquero.
        """
        zone_ids = [s.strip() for s in spot.get("species_ids", "").split(",") if s.strip()]
        candidates = [sp for sp in FISH_SPECIES if sp["id"] in zone_ids]
        if not candidates:
            candidates = FISH_SPECIES[:3]

        # Si el nombre del archivo coincide con una especie, priorizarla
        fname = os.path.basename(image_path).lower()
        primary = candidates[0]
        for sp in FISH_SPECIES:
            if sp["id"] in fname or sp["name"].split(" ")[0].lower() in fname:
                primary = sp
                break

        alt_names = ", ".join(c["name"] for c in candidates[:3] if c["id"] != primary["id"])
        txt = (
            f"[color=2dd4bf][b]Especie probable en {spot['name']}:[/b][/color] {primary['name']} ({primary['scientific']})\n\n"
            f"[color=f5b82e][b]Talla Minima DINARA / CARU:[/b][/color] {primary['min_cm']} cm\n"
            f"[color=fb7185][b]Estado de Veda:[/b][/color] {primary['veda']}\n\n"
            f"[color=2dd4bf][b]Rasgos para confirmar en mano:[/b][/color]\n{primary['id_tips']}\n\n"
            f"[color=f5b82e][b]Otras especies frecuentes en este punto:[/b][/color] {alt_names or 'Ver Enciclopedia'}"
        )
        return (
            f"ESCANEO DE CAMPO: {primary['name'].upper()}",
            f"Minimo legal {primary['min_cm']} cm | {spot['department'].split('/')[0].strip()}",
            txt,
        )

    def analyze_fish_photo(self, image_path: str, spot: dict) -> tuple:
        """
        Analiza una foto real (camara o galeria).
        Usa el servidor IA de PiqueUY si esta configurado; si no hay senal, usa el clasificador offline de campo.
        """
        if not image_path or not os.path.exists(image_path):
            return (
                "Foto no encontrada",
                "Volve a capturar o elegir una imagen",
                "No se pudo leer el archivo de imagen seleccionado.",
            )

        ext = os.path.splitext(image_path)[1].lower()
        mime = "image/png" if ext == ".png" else "image/jpeg"

        if self.proxy_url or self.api_key:
            try:
                with open(image_path, "rb") as f:
                    raw = f.read()
                b64_img = base64.b64encode(raw).decode("ascii")
                prompt = (
                    "Eres un biologo pesquero y guia experto de Uruguay (DINARA / CARU).\n"
                    f"El pescador esta en {spot['name']} ({spot['department']}, agua: {spot['water_type']}).\n"
                    "Analiza esta foto:\n"
                    "1) Si es un pez: indica su nombre comun en Uruguay, nombre cientifico, si es de agua dulce o salada, "
                    "talla minima legal DINARA/CARU en cm, si tiene veda reproductiva y 1 tip de devolucion o cocina.\n"
                    "2) Si es una foto del agua/costa: indica que estructura ves y que senuelo o carnada conviene tirar ahi.\n"
                    "Se claro, directo y en espanol rioplatense."
                )
                ans = self._call_cloud_vision(b64_img, mime, prompt)
                if ans:
                    return (
                        "IDENTIFICACION VISUAL IA",
                        f"Captura analizada en {spot['department'].split('/')[0].strip()}",
                        ans,
                    )
            except Exception:
                pass

        return self._offline_match_species(image_path, spot)
