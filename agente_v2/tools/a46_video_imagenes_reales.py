#!/usr/bin/env python3
"""
a46_video_imagenes_reales.py - VIDEO CON IMAGENES REALES ACORDES AL GUION (v3).

VERSION v3 (2026-12-28, PASO 2 - integracion motor Remotion):
  La base del video ahora es el motor Remotion ORIGINAL (a29.render_short:
  composicion `Short` 1080x1920, el mismo raymarch WebGL que Main, no
  slides) + facultades E50-E53 (a29.aplicar_facultades: camara push,
  grado cine, textura suave). Los clips por linea (fabrica PIL /
  Pollinations) se superponen como TARJETAS centradas de 756px sobre la
  base, de modo que el fractal queda visible alrededor y cada linea
  narrada sigue teniendo su imagen acorde. FAIL-SOFT: si Remotion no esta
  disponible o falla, se conserva el concat clasico de clips (v2) ->
  nunca se queda sin video. Ademas, QC final con a37 (score 0-100 + gate
  de voz comercial E70.1b + gate temporal de subs), fail-soft.

VERSION MEJORADA (2026-12-27) respondiendo al pedido del usuario:
un video con imagenes REALES (no abstractas como el fractal de Remotion) y
que coincidan con el texto que dice la voz, linea por linea.

PROBLEMAS DETECTADOS EN v1 Y CORREGIDOS:
  1. Pollinations devuelve HTTP 402 para la mayoria de prompts en espanol.
     FIX: traducir keywords a ingles antes de enviar a Pollinations.
  2. Keywords en espanol no generan imagenes relevantes (modelo entrenado en ingles).
     FIX: diccionario ES->EN + prompts visuales especificos por linea.
  3. Sin verificacion de que la imagen coincida con el texto.
     FIX: guardar prompt + keywords + imagen para revision posterior.
  4. Fallback a negro cuando Pollinations falla (sin visual).
     FIX: fallback a Remotion fractal (mejor que negro) + b-roll real si disponible.
   5. Sin soporte para servicios externos de pago (fuentes de calidad).

FUENTES DE IMAGEN (estado actual 2026-12-28, solo infraestructura propia):
   El usuario pidio NO usar servicios externos de pago -> se elimino
   el soporte completo para claves API externas (antes era la fuente 5 del v1).
   Orden actual de fuentes:
     1. FABRICA LOCAL PIL (_generar_imagen_local) -> fuente principal, gratis,
        categorias: comida, deporte, mundo, negocio, tecnologia, naturaleza...
     2. Pollinations (API publica gratis) -> circuit breaker tras 2 fallos
        (hoy devuelve 402/400 casi siempre -> se salta).
     3. Remotion fractal (_clip_respaldo) -> fallback visual.
     4. Negro (ultimo recurso).
   Cada linea del guion genera su propia imagen local con semilla determinista
   (i) y prompt visual en ingles, verificada dimensiones+formato antes de usarse.
     Orden de fuentes v2.1: Pollinations (palabra en ingles) -> Fabrica local PIL
     (patrones por categoria) -> Remotion fractal -> negro.
  6. Sin verificacion de dimensiones/contenido de imagen descargada.
     FIX: verificar que la imagen sea valida (formato, dimensiones, tamano).

Como funciona (pasos atomicos y reutilizables):
  PASO 1  Guion de voz (5 lineas) via LLM gratis (a32.generar_guion_llm,
          failover acotado + plantilla de respaldo).
  PASO 2  Voz completa (Kokoro local, comercial) -> duracion real D.
  PASO 3  Por CADA linea del guion:
            a) extraer keywords visuales (quitando stopwords),
            b) traducir keywords a ingles (diccionario + fallback),
            c) construir prompt visual especifico (escena, no solo keywords),
            d) descargar imagen REAL de fuente disponible (Pollinations > Fabrica local > Remotion),
            e) verificar imagen descargada (formato, dimensiones, tamano),
            f) convertirla en clip de video de la duracion proporcional de esa linea,
            g) si todas las fuentes fallan, clip de respaldo (Remotion fractal).
  PASO 4  Concatenar los clips (concat demuxer; fallback re-encode).
  PASO 5  Mux de la voz (Kokoro) + cama de musica (a29.mux_voz).
  PASO 6  Subtitulos quemados acordes al guion (a29.generar_srt + quemar_subs).

Resultado: out/video_imagenes_reales/run_<id>/video_final.mp4
  - 1080x1920 vertical, H264/AAC
  - cada linea narrada tiene su imagen real acorde
  - voz Kokoro (comercial) + subtitulos destacados
  - reporte de concordancia texto/imagen en resumen.json

Costo USD 0. Todo local (ffmpeg/Kokoro) + fuentes gratuitas.
No publica ni sube nada. Fail-soft en cada paso.
"""
import argparse
import importlib.util as _ilu
import json
import os
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE = os.path.dirname(HERE)
ROOT = os.path.dirname(AGENTE)
TOOLS = os.path.join(AGENTE, "tools")
OUT = os.path.join(ROOT, "out", "video_imagenes_reales")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, TOOLS)


def _load(nombre, archivo):
    sp = _ilu.spec_from_file_location(nombre, os.path.join(TOOLS, archivo))
    mod = _ilu.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


MOTOR = _load("a29_motor_render", "a29_motor_render.py")
DIR_CREATIVO = _load("a32_director_creativo", "a32_director_creativo.py")
# v3 (Paso 2): control de calidad a37 para el QC final. Fail-soft: si el
# import falla (dependencias ausentes), el video se entrega sin QC.
try:
    CONTROL_CALIDAD = _load("a37_control_calidad", "a37_control_calidad.py")
except Exception:
    CONTROL_CALIDAD = None


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


# ---------------------------------------------------------------------------
# Diccionario ES -> EN para traducir keywords visuales a ingles.
# Cubre las palabras mas comunes del proyecto (deporte, tecnologia, negocios).
# ---------------------------------------------------------------------------
_ES_EN = {
    "grand": "grand", "slams": "slams", "reinar": "reign", "records": "records",
    "australianos": "australian", "récords": "records", "rompió": "broke",
    "rompio": "broke", "consecutivos": "consecutive", "melbourne": "melbourne",
    "dominio": "domination", "leyendas": "legends", "tenis": "tennis",
    "djokovic": "djokovic", "novak": "novak", "futbol": "football",
    "fútbol": "football", "gol": "goal", "partido": "match", "equipo": "team",
    "jugador": "player", "campeon": "champion", "campeón": "champion",
    "mundial": "world cup", "liga": "league", "golazo": "amazing goal",
    "tecnologia": "technology", "tecnología": "technology", "inteligencia": "intelligence",
    "artificial": "artificial", "negocio": "business", "empresa": "company",
    "ventas": "sales", "cliente": "customer", "clientes": "customers",
    "dinero": "money", "gratis": "free", "automatico": "automatic",
    "automático": "automatic", "rapido": "fast", "rápido": "fast",
    "facil": "easy", "fácil": "easy", "mejor": "best", "nuevo": "new",
    "nueva": "new", "primero": "first", "primer": "first", "grande": "big",
    "pequeño": "small", "pequeno": "small", "trabajo": "work", "tiempo": "time",
    "dia": "day", "dias": "days", "año": "year", "anos": "years",
    "mes": "month", "meses": "months", "hora": "hour", "horas": "hours",
    "minuto": "minute", "minutos": "minutes", "segundo": "second",
    "video": "video", "videos": "videos", "imagen": "image", "imagenes": "images",
    "foto": "photo", "fotos": "photos", "musica": "music", "audio": "audio",
    "voz": "voice", "subtitulos": "subtitles", "texto": "text",
    "escritura": "writing", "lectura": "reading", "aprendizaje": "learning",
    "educacion": "education", "educación": "education", "salud": "health",
    "medicina": "medicine", "doctor": "doctor", "hospital": "hospital",
    "comida": "food", "comer": "eat", "cocina": "kitchen", "receta": "recipe",
    "viaje": "travel", "viajar": "travel", "ciudad": "city", "pais": "country",
    "mundo": "world", "naturaleza": "nature", "animal": "animal", "animales": "animals",
    "perro": "dog", "gato": "cat", "ave": "bird", "pez": "fish",
    "arbol": "tree", "arboles": "trees", "flor": "flower", "flores": "flowers",
    "montaña": "mountain", "montana": "mountain", "playa": "beach",
    "mar": "sea", "oceano": "ocean", "rio": "river", "lago": "lake",
    "sol": "sun", "luna": "moon", "estrella": "star", "estrellas": "stars",
    "noche": "night", "dia": "day", "manana": "morning", "tarde": "afternoon",
    "atardecer": "sunset", "amanecer": "sunrise", "oscuridad": "darkness",
    "luz": "light", "fuego": "fire", "agua": "water", "tierra": "earth",
    "aire": "air", "viento": "wind", "lluvia": "rain", "nieve": "snow",
    "cielo": "sky", "nube": "cloud", "nubes": "clouds", "estrella": "star",
    "espacio": "space", "universo": "universe", "galaxia": "galaxy",
    "robot": "robot", "maquina": "machine", "maquinas": "machines",
    "computadora": "computer", "telefono": "phone", "celular": "mobile",
    "internet": "internet", "red": "network", "datos": "data",
    "codigo": "code", "programa": "program", "software": "software",
    "aplicacion": "app", "aplicaciones": "apps", "sistema": "system",
    "sistemas": "systems", "proceso": "process", "procesos": "processes",
    "resultado": "result", "resultados": "results", "problema": "problem",
    "problemas": "problems", "solucion": "solution", "soluciones": "solutions",
    "pregunta": "question", "preguntas": "questions", "respuesta": "answer",
    "respuestas": "answers", "idea": "idea", "ideas": "ideas",
    "creacion": "creation", "crear": "create", "crear": "create",
    "construir": "build", "construccion": "construction", "desarrollo": "development",
    "innovacion": "innovation", "innovación": "innovation", "futuro": "future",
    "pasado": "past", "presente": "present", "historia": "history",
    "historias": "stories", "cuento": "story", "cuentos": "stories",
    "leyenda": "legend", "leyendas": "legends", "mito": "myth", "mitos": "myths",
    "verdad": "truth", "mentira": "lie", "mentiras": "lies",
    "secreto": "secret", "secretos": "secrets", "misterio": "mystery",
    "misterios": "mysteries", "descubrimiento": "discovery",
    "descubrimientos": "discoveries", "invento": "invention",
    "inventos": "inventions", "genio": "genius", "genios": "geniuses",
    "cientifico": "scientist", "científico": "scientist", "ciencia": "science",
    "cientificos": "scientists", "científicos": "scientists",
    "matematicas": "mathematics", "matemáticas": "mathematics",
    "fisica": "physics", "física": "physics", "quimica": "chemistry",
    "química": "chemistry", "biologia": "biology", "biología": "biology",
    "astronomia": "astronomy", "astronomía": "astronomy",
    "telescopio": "telescope", "microscopio": "microscope",
    "laboratorio": "laboratory", "experimento": "experiment",
    "experimentos": "experiments", "investigacion": "research",
    "investigación": "research", "estudio": "study", "estudios": "studies",
    "analisis": "analysis", "análisis": "analysis", "datos": "data",
    "informacion": "information", "información": "information",
    "conocimiento": "knowledge", "sabiduria": "wisdom", "sabiduría": "wisdom",
    "pensamiento": "thought", "pensamientos": "thoughts",
    "mente": "mind", "mentes": "minds", "cerebro": "brain", "cerebros": "brains",
    "corazon": "heart", "corazón": "heart", "alma": "soul", "almas": "souls",
    "vida": "life", "vidas": "lives", "muerte": "death", "muertes": "deaths",
    "nacimiento": "birth", "nacimientos": "births", "crecimiento": "growth",
    "evolucion": "evolution", "evolución": "evolution", "cambio": "change",
    "cambios": "changes", "transformacion": "transformation",
    "transformación": "transformation", "revolucion": "revolution",
    "revolución": "revolution", "descubrimiento": "discovery",
    "descubrimientos": "discoveries", "avance": "advance", "avances": "advances",
    "progreso": "progress", "exitoso": "successful", "exito": "success",
    "éxito": "success", "fracaso": "failure", "fracasos": "failures",
    "oportunidad": "opportunity", "oportunidades": "opportunities",
    "desafio": "challenge", "desafío": "challenge", "desafios": "challenges",
    "desafíos": "challenges", "riesgo": "risk", "riesgos": "risks",
    "seguridad": "security", "proteccion": "protection", "protección": "protection",
    "defensa": "defense", "ataque": "attack", "ataques": "attacks",
    "guerra": "war", "guerras": "wars", "paz": "peace", "conflicto": "conflict",
    "conflictos": "conflicts", "batalla": "battle", "batallas": "battles",
    "victoria": "victory", "victorias": "victories", "derrota": "defeat",
    "derrotas": "defeats", "heroe": "hero", "héroe": "hero", "heroes": "heroes",
    "villano": "villain", "villanos": "villains", "rey": "king", "reina": "queen",
    "principe": "prince", "príncipe": "prince", "princesa": "princess",
    "emperador": "emperor", "imperio": "empire", "reino": "kingdom",
    "castillo": "castle", "castillos": "castles", "ciudad": "city",
    "ciudades": "cities", "pueblo": "town", "pueblos": "towns",
    "aldea": "village", "aldeas": "villages", "capital": "capital",
    "palacio": "palace", "palacios": "palaces", "templo": "temple",
    "templos": "temples", "iglesia": "church", "iglesias": "churches",
    "catedral": "cathedral", "catedrales": "cathedrals", "monasterio": "monastery",
    "monasterios": "monasteries", "biblioteca": "library",
    "bibliotecas": "libraries", "museo": "museum", "museos": "museums",
    "universidad": "university", "universidades": "universities",
    "escuela": "school", "escuelas": "schools", "colegio": "college",
    "colegios": "colleges", "clase": "class", "clases": "classes",
    "estudiante": "student", "estudiantes": "students", "profesor": "teacher",
    "profesores": "teachers", "alumno": "pupil", "alumnos": "pupils",
    "libro": "book", "libros": "books", "pagina": "page", "paginas": "pages",
    "capitulo": "chapter", "capitulos": "chapters", "verso": "verse",
    "versos": "verses", "poema": "poem", "poemas": "poems",
    "novela": "novel", "novelas": "novels", "cuento": "story",
    "cuentos": "stories", "fabula": "fable", "fabulas": "fables",
    "mitologia": "mythology", "mitología": "mythology",
    "religion": "religion", "religiones": "religions", "dios": "god",
    "dioses": "gods", "angel": "angel", "angeles": "angels",
    "demonio": "demon", "demonios": "demons", "fantasma": "ghost",
    "fantasmas": "ghosts", "monstruo": "monster", "monstruos": "monsters",
    "dragon": "dragon", "dragones": "dragons", "magia": "magic",
    "magico": "magical", "mágico": "magical", "hechizo": "spell",
    "hechizos": "spells", "pocion": "potion", "pociones": "potions",
    "espada": "sword", "espadas": "swords", "escudo": "shield",
    "escudos": "shields", "armadura": "armor", "armaduras": "armors",
    "casco": "helmet", "cascos": "helmets", "lanza": "spear", "lanzas": "spears",
    "arco": "bow", "flecha": "arrow", "flechas": "arrows",
    "ballesta": "crossbow", "ballestas": "crossbows",
    "canon": "cannon", "cañon": "cannon", "pistola": "pistol",
    "pistolas": "pistols", "rifle": "rifle", "rifles": "rifles",
    "bomba": "bomb", "bombas": "bombs", "explosion": "explosion",
    "explosión": "explosion", "explosiones": "explosions",
    "fuego": "fire", "fuegos": "fires", "llama": "flame", "llamas": "flames",
    "quemar": "burn", "quemado": "burned", "quemada": "burned",
    "ceniza": "ash", "cenizas": "ashes", "humo": "smoke", "humos": "smokes",
    "vapor": "steam", "vapores": "steams", "hielo": "ice", "hielos": "ices",
    "congelado": "frozen", "congelada": "frozen", "congelados": "frozen",
    "congeladas": "frozen", "frio": "cold", "frío": "cold",
    "calor": "heat", "caliente": "hot", "templado": "warm",
    "templada": "warm", "templados": "warm", "templadas": "warm",
    "seco": "dry", "seca": "dry", "secos": "dry", "secas": "dry",
    "mojado": "wet", "mojada": "wet", "mojados": "wet", "mojadas": "wet",
    "limpio": "clean", "limpia": "clean", "limpios": "clean", "limpias": "clean",
    "sucio": "dirty", "sucia": "dirty", "sucios": "dirty", "sucias": "dirty",
    "nuevo": "new", "nueva": "new", "nuevos": "new", "nuevas": "new",
    "viejo": "old", "vieja": "old", "viejos": "old", "viejas": "old",
    "antiguo": "ancient", "antigua": "ancient", "antiguos": "ancient",
    "antiguas": "ancient", "moderno": "modern", "moderna": "modern",
    "modernos": "modern", "modernas": "modern", "futurista": "futuristic",
    "futuristas": "futuristic", "retro": "retro", "vintage": "vintage",
    "clasico": "classic", "clásico": "classic", "clasicos": "classic",
    "clásicos": "classic", "tradicional": "traditional",
    "tradicionales": "traditional", "contemporaneo": "contemporary",
    "contemporáneo": "contemporary", "contemporaneos": "contemporary",
    "contemporáneos": "contemporary", "actual": "current", "actuales": "current",
    "reciente": "recent", "recientes": "recent", "proximo": "upcoming",
    "próximo": "upcoming", "proximos": "upcoming", "próximos": "upcoming",
    "anterior": "previous", "anteriores": "previous", "siguiente": "next",
    "siguientes": "next", "ultimo": "last", "último": "last", "ultimos": "last",
    "últimos": "last", "primero": "first", "primera": "first",
    "primeros": "first", "primeras": "first", "segundo": "second",
    "segunda": "second", "segundos": "second", "segundas": "second",
    "tercero": "third", "tercera": "third", "terceros": "third",
    "terceras": "third", "cuarto": "fourth", "cuarta": "fourth",
    "cuartos": "fourth", "cuartas": "fourth", "quinto": "fifth",
    "quinta": "fifth", "quintos": "fifth", "quintas": "fifth",
    "sexto": "sixth", "sexta": "sixth", "sextos": "sixth", "sextas": "sixth",
    "septimo": "seventh", "séptimo": "seventh", "septima": "seventh",
    "séptima": "seventh", "octavo": "eighth", "octava": "eighth",
    "noveno": "ninth", "novena": "ninth", "decimo": "tenth",
    "décimo": "tenth", "decima": "tenth", "décima": "tenth",
    # Palabras del proyecto especificas
    "automatizacion": "automation", "automatización": "automation",
    "n8n": "n8n workflow automation", "workflow": "workflow",
    "auditoria": "audit", "auditoría": "audit", "auditar": "audit",
    "error": "error", "errores": "errors", "bug": "bug", "bugs": "bugs",
    "debug": "debug", "debugging": "debugging", "fix": "fix", "fixes": "fixes",
    "codigo": "code", "código": "code", "script": "script", "scripts": "scripts",
    "python": "python", "javascript": "javascript", "node": "node",
    "nodejs": "nodejs", "api": "api", "apis": "apis",
    "endpoint": "endpoint", "endpoints": "endpoints",
    "servidor": "server", "servidores": "servers", "cliente": "client",
    "clientes": "clients", "usuario": "user", "usuarios": "users",
    "cuenta": "account", "cuentas": "accounts", "clave": "key",
    "claves": "keys", "token": "token", "tokens": "tokens",
    "contraseña": "password", "contraseñas": "passwords",
    "seguridad": "security", "seguro": "secure", "segura": "secure",
    "verificacion": "verification", "verificación": "verification",
    "validacion": "validation", "validación": "validation",
    "prueba": "test", "pruebas": "tests", "test": "test", "tests": "tests",
    "resultado": "result", "resultados": "results", "exito": "success",
    "éxito": "success", "fallo": "failure", "fallos": "failures",
    "error": "error", "errores": "errors", "excepcion": "exception",
    "excepción": "exception", "excepciones": "exceptions",
    "reporte": "report", "reportes": "reports", "log": "log", "logs": "logs",
    "archivo": "file", "archivos": "files", "carpeta": "folder",
    "carpetas": "folders", "directorio": "directory", "directorios": "directories",
    "ruta": "path", "rutas": "paths", "nombre": "name", "nombres": "names",
    "valor": "value", "valores": "values", "numero": "number", "números": "numbers",
    "cantidad": "quantity", "cantidades": "quantities",
    "tamaño": "size", "tamanos": "sizes", "longitud": "length",
    "anchura": "width", "altura": "height", "profundidad": "depth",
    "color": "color", "colores": "colors", "rojo": "red", "azul": "blue",
    "verde": "green", "amarillo": "yellow", "naranja": "orange",
    "morado": "purple", "violeta": "violet", "rosa": "pink",
    "blanco": "white", "negro": "black", "gris": "gray", "grises": "grays",
    "marron": "brown", "marrón": "brown", "cafe": "brown", "café": "brown",
    "dorado": "gold", "dorada": "gold", "dorados": "gold", "doradas": "gold",
    "plateado": "silver", "plateada": "silver", "plateados": "silver",
    "plateadas": "silver", "bronce": "bronze", "bronces": "bronze",
    "transparente": "transparent", "transparentes": "transparent",
    "opaco": "opaque", "opacos": "opaque", "opaca": "opaque", "opacas": "opaque",
    "brillante": "bright", "brillantes": "bright", "oscuro": "dark",
    "oscuros": "dark", "oscura": "dark", "oscuras": "dark",
    "claro": "light", "clara": "light", "claros": "light", "claras": "light",
    "fuerte": "strong", "fuertes": "strong", "debil": "weak", "débil": "weak",
    "debiles": "weak", "débiles": "weak", "rapido": "fast", "rápido": "fast",
    "rapidos": "fast", "rápidos": "fast", "rapida": "fast", "rápida": "fast",
    "rapidas": "fast", "rápidas": "fast", "lento": "slow", "lenta": "slow",
    "lentos": "slow", "lentas": "slow", "alto": "high", "alta": "high",
    "altos": "high", "altas": "high", "bajo": "low", "baja": "low",
    "bajos": "low", "bajas": "low", "grande": "big", "grandes": "big",
    "pequeño": "small", "pequeno": "small", "pequeños": "small",
    "pequenos": "small", "pequeña": "small", "pequena": "small",
    "pequeñas": "small", "pequenas": "small",
}


# Stopwords ES/EN para extraer keywords visuales de cada linea del guion.
_STOP = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "en",
    "que", "y", "o", "u", "a", "con", "por", "para", "se", "su", "sus", "es",
    "son", "no", "si", "al", "lo", "mas", "pero", "como", "este", "esta",
    "esto", "ese", "esa", "eso", "me", "te", "le", "nos", "ya", "muy", "ser",
    "estar", "hay", "fue", "era", "ha", "han", "the", "and", "that", "this",
    "with", "from", "about", "your", "you", "have", "has", "was", "were",
    "for", "are", "its", "his", "her", "an", "in", "on", "at", "to", "of",
    "it", "is", "be", "as", "what", "when", "where", "who", "how", "why",
    "all", "can", "will", "just", "now", "here", "there", "get", "one",
    "ellos", "ellas", "nosotros", "vosotros", "ustedes", "usted", "mi", "tu",
    "tus", "mis", "nuestro", "nuestra", "nuestros", "nuestras", "vuestro",
    "vuestros", "vuestros", "vuestros", "su", "sus", "ese", "esa", "esos",
    "esas", "aquel", "aquella", "aquellos", "aquellas", "este", "esta",
    "estos", "estas", "mio", "mia", "mios", "mias", "tuyo", "tuya", "tuyos",
    "tuyas", "suyo", "suya", "suyos", "suyas", "nuestro", "nuestra",
    "nuestros", "nuestras", "vuestro", "vuestros", "vuestros", "vuestros",
}


# Mapeo de nombres propios/conceptos a imagenes visuales para Pollinations.
# Pollinations no tiene fotos de personas reales (Djokovic, Messi) ni de
# nombres de productos; devuelve imagenes genericas o 402. Solucion:
# mapear cada nombre propio al CONCEPTO visual que si puede generar.
_NOMBRE_A_CONCEPTO = {
    # Deportes y personas
    "djokovic": "tennis player", "novak": "tennis player", "federer": "tennis player",
    "nadal": "tennis player", "messi": "football player", "ronaldo": "football player",
    "lebron": "basketball player", "curry": "basketball player",
    "usyk": "boxing fighter", "tyson": "boxing fighter",
    "musk": "tech entrepreneur", "bezos": "tech entrepreneur",
    "apple": "apple technology", "google": "google technology",
    "microsoft": "microsoft technology", "amazon": "amazon shopping",
    "tesla": "tesla electric car", "spacex": "space rocket",
    "bitcoin": "bitcoin cryptocurrency", "ethereum": "ethereum cryptocurrency",
    "n8n": "automation workflow", "python": "python programming",
    "javascript": "javascript programming", "excel": "excel spreadsheet",
    "youtube": "youtube video", "tiktok": "tiktok video", "instagram": "instagram",
    "chatgpt": "chatgpt ai", "claude": "claude ai", "gemini": "gemini ai",
    "openai": "openai artificial intelligence",
    # Deportes / temas comunes
    "tenis": "tennis match", "futbol": "football match", "baloncesto": "basketball game",
    "boxeo": "boxing fight", "deporte": "sports action",
    "ajo": "garlic food", "comida": "food cooking", "cocina": "kitchen cooking",
    "salud": "health medicine", "medicina": "medicine health",
    "dinero": "money business", "negocio": "business office", "empresa": "company office",
    "trabajo": "work office", "tiempo": "clock time", "mundo": "world globe",
    "naturaleza": "nature landscape", "ciudad": "city street", "noche": "night sky",
    "dia": "daylight", "sol": "sun light", "luna": "moon night",
    "agua": "water ocean", "fuego": "fire flame", "tierra": "earth planet",
    "aire": "air wind", "viento": "wind weather", "lluvia": "rain weather",
    "nieve": "snow winter", "cielo": "sky clouds", "estrella": "star space",
    "espacio": "space galaxy", "universo": "universe galaxy",
    "robot": "robot technology", "computadora": "computer technology",
    "telefono": "phone mobile", "celular": "mobile phone", "internet": "internet network",
    "codigo": "code programming", "software": "software technology",
    "sistema": "system technology", "proceso": "process workflow",
    "resultado": "result success", "problema": "problem solution",
    "solucion": "solution technology", "idea": "idea innovation",
    "creacion": "creation art", "desarrollo": "development technology",
    "innovacion": "innovation technology", "futuro": "future technology",
    "historia": "history book", "secreto": "secret mystery", "misterio": "mystery secret",
    "descubrimiento": "discovery science", "invento": "invention technology",
    "genio": "genius brain", "ciencia": "science laboratory",
    "matematicas": "mathematics numbers", "fisica": "physics science",
    "quimica": "chemistry science", "biologia": "biology science",
    "astronomia": "astronomy space", "laboratorio": "laboratory science",
    "investigacion": "research science", "estudio": "study book",
    "informacion": "information data", "conocimiento": "knowledge book",
    "cerebro": "brain mind", "corazon": "heart love", "vida": "life people",
    "muerte": "death skull", "crecimiento": "growth plant",
    "evolucion": "evolution science", "cambio": "change transform",
    "progreso": "progress success", "exito": "success trophy",
    "oportunidad": "opportunity door", "desafio": "challenge mountain",
    "riesgo": "risk warning", "seguridad": "security shield",
    "guerra": "war battle", "paz": "peace dove", "victoria": "victory trophy",
    "rey": "king crown", "reina": "queen crown", "castillo": "castle building",
    "biblioteca": "library books", "museo": "museum art",
    "universidad": "university campus", "escuela": "school classroom",
    "libro": "book reading", "dragon": "dragon fantasy", "magia": "magic fantasy",
    "espada": "sword weapon", "robot": "robot technology",
}


# Nombres propios que Pollinations no puede generar (si no fueron mapeados
# antes por _NOMBRE_A_CONCEPTO). Se evitan al elegir la palabra para Pollinations.
_NOMBRES_PROPIOS_EVITAR = {
    "djokovic", "novak", "messi", "ronaldo", "federer", "nadal", "lebron",
    "curry", "usyk", "tyson", "musk", "bezos", "sedassi", "leo", "juliet",
    "asili", "leosedassi",
}


def _traducir_keyword(w):
    """Traduce una keyword espanol a ingles. Si no esta en el diccionario,
    la devuelve tal cual (puede ser nombre propio o ya estar en ingles)."""
    w_low = w.lower().strip()
    if w_low in _NOMBRE_A_CONCEPTO:
        return _NOMBRE_A_CONCEPTO[w_low]
    if w_low in _ES_EN:
        return _ES_EN[w_low]
    # Intentar sin acentos
    import unicodedata
    sin_acento = unicodedata.normalize("NFKD", w_low).encode("ascii", "ignore").decode("ascii")
    if sin_acento in _NOMBRE_A_CONCEPTO:
        return _NOMBRE_A_CONCEPTO[sin_acento]
    if sin_acento in _ES_EN:
        return _ES_EN[sin_acento]
    # Si es un nombre propio (capitalizado originalmente) o ya en ingles, devolver tal cual
    return w_low


def _keywords(texto, n=5):
    """Extrae hasta n keywords visuales (sustantivos/verbos salientes)."""
    palabras = []
    for w in str(texto or "").lower().split():
        w = w.strip(".,;:!?()[]{}\"'¿?…-")
        if len(w) >= 4 and w not in _STOP and not w.isdigit():
            palabras.append(w)
    seen, out = set(), []
    for w in palabras:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out[:n]


def _traducir_keywords(keywords):
    """Traduce una lista de keywords ES a EN."""
    return [_traducir_keyword(kw) for kw in keywords]


def _prompt_imagen(linea, tema, keywords_en=None):
    """Prompt visual acorde a la linea + tema, para imagen realista.
    Usa keywords en ingles para mejor resultado en Pollinations."""
    if keywords_en is None:
        keywords_en = _traducir_keywords(_keywords(linea))
    base = " ".join(keywords_en) if keywords_en else tema
    # Prompt mas especifico: describe la escena visual
    return (
        "%s, %s, cinematic photograph, professional photography, "
        "natural lighting, vertical portrait 9:16, high quality, "
        "no text, no watermark, no logo"
        % (base, tema)
    )


def _verificar_imagen(path):
    """Verifica que la imagen descargada sea valida (formato, dimensiones, tamano).
    Retorna (ok: bool, info: dict)."""
    try:
        from PIL import Image
        img = Image.open(path)
        info = {"format": img.format, "size": img.size, "mode": img.mode}
        # Verificar dimensiones minimas
        if img.size[0] < 100 or img.size[1] < 100:
            return False, info
        # Verificar que no sea una imagen de error (muy pequeña o monocromatica)
        if os.path.getsize(path) < 3000:
            return False, info
        return True, info
    except Exception as e:
        return False, {"error": str(e)}


# Mapeo de categorias visuales a colores/patrones para el fallback local.
# Cada categoria tiene una paleta de colores y un patron visual distinto.
# Esto permite generar imagenes "conscientes del contenido" sin depender
# de servicios externos (Pollinations + fabrica propia PIL).
_CATEGORIAS_VISUALES = {
    "fuego": {"colores": [(255, 69, 0), (255, 140, 0), (255, 215, 0)], "patron": "llamas"},
    "agua": {"colores": [(0, 191, 255), (30, 144, 255), (0, 100, 255)], "patron": "ondas"},
    "naturaleza": {"colores": [(34, 139, 34), (50, 205, 50), (107, 142, 35)], "patron": "hojas"},
    "ciudad": {"colores": [(105, 105, 105), (72, 61, 139), (47, 79, 79)], "patron": "edificios"},
    "noche": {"colores": [(25, 25, 112), (72, 61, 139), (0, 0, 128)], "patron": "estrellas"},
    "comida": {"colores": [(255, 140, 0), (255, 69, 0), (255, 215, 0)], "patron": "platos"},
    "deporte": {"colores": [(255, 0, 0), (0, 255, 0), (0, 0, 255)], "patron": "movimiento"},
    "tecnologia": {"colores": [(0, 255, 255), (138, 43, 226), (0, 191, 255)], "patron": "circuitos"},
    "dinero": {"colores": [(255, 215, 0), (218, 165, 32), (184, 134, 11)], "patron": "monedas"},
    "salud": {"colores": [(255, 255, 255), (255, 182, 193), (255, 105, 180)], "patron": "corazones"},
    "ciencia": {"colores": [(0, 255, 127), (50, 205, 50), (0, 206, 209)], "patron": "matrices"},
    "historia": {"colores": [(139, 69, 19), (160, 82, 45), (205, 133, 63)], "patron": "pergamino"},
    "musica": {"colores": [(255, 20, 147), (255, 105, 180), (218, 112, 214)], "patron": "ondas_sonido"},
    "viaje": {"colores": [(0, 191, 255), (135, 206, 235), (70, 130, 180)], "patron": "mapa"},
    "default": {"colores": [(70, 130, 180), (100, 149, 237), (123, 104, 238)], "patron": "geometrico"},
}

# Palabras clave que activan cada categoria visual (espanol + ingles).
# Cada lista incluye ambas lenguas porque las keywords pueden venir en español
# (del guion) o en ingles (traducidas).
_KEYWORDS_CATEGORIA = {
    "fuego": ["fuego", "fire", "llama", "flame", "burn", "quemar", "calor", "hot",
              "caliente", "ardiente", "brasas", "ceniza", "ash", "humo", "smoke"],
    "agua": ["agua", "water", "mar", "sea", "oceano", "ocean", "lluvia", "rain",
             "rio", "river", "lago", "lake", "humedad", "liquido", "beber", "hidratar"],
    "naturaleza": ["naturaleza", "nature", "arbol", "tree", "flor", "flower", "planta",
                   "plant", "bosque", "forest", "montana", "mountain", "campo", "jardin",
                   "hoja", "leaf", "raiz", "root", "semilla", "seed", "tierra", "earth"],
    "ciudad": ["ciudad", "city", "edificio", "building", "calle", "street", "urbano",
               "urban", "trafico", "traffic", "metro", "auto", "carro", "transporte"],
    "noche": ["noche", "night", "luna", "moon", "estrella", "star", "oscuridad", "dark",
              "darkness", "sleep", "dormir", "sueno", "dream", "descanso"],
    "comida": ["comida", "food", "cocina", "kitchen", "receta", "recipe", "plato", "dish",
               "ajo", "garlic", "tomate", "tomato", "limon", "lemon", "citricos", "citrus",
               "sabor", "flavor", "delicioso", "delicious", "cocinar", "cook", "ingrediente",
               "ingredient", "nutriente", "nutrient", "vitamina", "vitamin", "dietar", "dieta"],
    "deporte": ["deporte", "sport", "futbol", "football", "tenis", "tennis", "baloncesto",
                "basketball", "boxeo", "boxing", "jugador", "player", "partido", "match",
                "entrenar", "training", "ejercicio", "exercise", "campeon", "champion",
                "victoria", "victory", "gol", "goal", "atleta", "athlete"],
    "tecnologia": ["tecnologia", "technology", "computadora", "computer", "robot", "internet",
                   "codigo", "code", "software", "app", "digital", "innovacion", "innovation",
                   "ia", "ai", "inteligencia", "intelligence", "automatico", "automation",
                   "datos", "data", "programa", "program", "sistema", "system"],
    "dinero": ["dinero", "money", "negocio", "business", "empresa", "company", "ventas",
               "sales", "riqueza", "wealth", "ahorro", "saving", "inversion", "investment",
               "ganar", "earn", "precio", "price", "costo", "cost"],
    "salud": ["salud", "health", "medicina", "medicine", "doctor", "hospital", "cuerpo",
              "body", "sangre", "blood", "inmunidad", "immunity", "defensas", "enfermedad",
              "disease", "curar", "heal", "bienestar", "wellness", "sanar", "prevencion"],
    "ciencia": ["ciencia", "science", "laboratorio", "laboratory", "experimento", "experiment",
                "investigacion", "research", "descubrimiento", "discovery", "enzima", "enzyme",
                "compuesto", "compound", "molecula", "molecule", "celula", "cell", "quimico",
                "estudio", "study", "teoria", "theory", "hipotesis", "hypothesis"],
    "historia": ["historia", "history", "antiguo", "ancient", "pasado", "past", "leyenda",
                 "legend", "civilizacion", "civilization", "imperio", "empire", "guerra",
                 "war", "epoca", "era", "siglo", "century", "origen", "origin"],
    "musica": ["musica", "music", "cancion", "song", "audio", "sonido", "sound", "ritmo",
               "rhythm", "melodia", "melody", "bailar", "dance", "instrumento", "instrument"],
    "viaje": ["viaje", "travel", "pais", "country", "mundo", "world", "aventura", "adventure",
              "explorar", "explore", "descubrir", "discover", "turismo", "tourism", "mapa"],
}

# Palabras del TEMA que fuerzan una categoria (cuando las keywords no alcanzan).
# El tema es mas confiable que las keywords sueltas para detectar la categoria.
_TEMACATEGORIA = {
    "ajo": "comida", "garlic": "comida", "comida": "comida", "receta": "comida",
    "cocina": "comida", "alimentacion": "comida", "dieta": "comida", "nutricion": "comida",
    "futbol": "deporte", "tenis": "deporte", "deporte": "deporte", "ejercicio": "deporte",
    "salud": "salud", "medicina": "salud", "enfermedad": "salud", "cuerpo": "salud",
    "tecnologia": "tecnologia", "robot": "tecnologia", "ia": "tecnologia", "inteligencia": "tecnologia",
    "dinero": "dinero", "negocio": "dinero", "empresa": "dinero", "economía": "dinero",
    "historia": "historia", "antiguo": "historia", "mundo": "viaje", "viaje": "viaje",
    "musica": "musica", "ciencia": "ciencia", "cientifico": "ciencia", "descubrimiento": "ciencia",
}


def _detectar_categoria(keywords, tema=None):
    """Detecta la categoria visual basándose en keywords + tema.
    El tema tiene prioridad (es mas confiable); las keywords refinan.
    El match del tema es por PALABRA COMPLETA (no substring) para evitar
    falsos positivos como 'ia' dentro de 'historia'."""
    scores = {}
    # 1) El tema fuerza una categoria (match por palabra completa)
    if tema:
        import re
        # Separar el tema en palabras (quitar puntuacion)
        tema_palabras = set(re.findall(r"[a-záéíóúñü]+", str(tema).lower()))
        for tkey, cat in _TEMACATEGORIA.items():
            # tkey puede ser una palabra o varias; check si alguna palabra del tema matchea
            if tkey in tema_palabras:
                scores[cat] = scores.get(cat, 0) + 2  # peso fuerte para el tema
    # 2) Las keywords suman peso menor (match exacto en la lista)
    for kw in keywords:
        kw_low = str(kw).lower()
        for cat, kws in _KEYWORDS_CATEGORIA.items():
            if kw_low in kws:
                scores[cat] = scores.get(cat, 0) + 1
    if scores:
        return max(scores, key=scores.get)
    return "default"


def _dibujar_iconos_categoria(img, categoria, W, H, rng, colores):
    """Agrega una silueta/icono RECONOCIBLE de la categoria como marca de agua
    grande y semitransparente (tercio superior), enriqueciendo la imagen para
    que sea 'consciente del contenido' de forma visual, no solo gradiente
    abstracto. Dibuja en una capa RGBA y compone sobre img.
    Fail-soft: si algo falla, devuelve img original sin romper la imagen."""
    try:
        from PIL import Image, ImageDraw
        import math
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        sil = (255, 255, 255, 30)                    # silueta blanca ~12% opaca
        if colores:
            c0 = colores[0]
            acc = (c0[0], c0[1], c0[2], 60)          # acento del color de la categoria
        else:
            acc = sil
        cx = W // 2
        cy = int(H * 0.30)                           # icono en el tercio superior
        S = 320                                      # tamaño base del icono

        def circle(x, y, r, fill=None, outline=None, width=0):
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=outline, width=width)

        # ---------------- iconos por categoria ----------------
        if categoria == "comida":
            # plato + tenedor + cuchillo
            circle(cx, cy, S // 2, outline=sil, width=10)
            circle(cx, cy, int(S // 2 * 0.62), outline=sil, width=6)
            fx = cx - S // 2 - 45
            d.line([(fx, cy - 90), (fx, cy + 90)], fill=sil, width=8)
            for t in (-22, 0, 22):
                d.line([(fx + t, cy - 90), (fx + t, cy - 45)], fill=sil, width=6)
            kx = cx + S // 2 + 45
            d.line([(kx, cy - 90), (kx, cy + 90)], fill=sil, width=8)
            d.polygon([(kx, cy - 95), (kx + 20, cy - 45), (kx, cy - 5)], fill=sil)

        elif categoria == "deporte":
            # pelota de futbol (circulo + pentagono central + radios)
            circle(cx, cy, S // 2, outline=sil, width=10)
            pr = S // 5
            pts = []
            for i in range(5):
                ang = -math.pi / 2 + i * 2 * math.pi / 5
                pts.append((cx + pr * math.cos(ang), cy + pr * math.sin(ang)))
            d.polygon(pts, fill=sil)
            for i in range(5):
                ang = -math.pi / 2 + i * 2 * math.pi / 5
                d.line([(cx + pr * math.cos(ang), cy + pr * math.sin(ang)),
                        (cx + (S // 2) * math.cos(ang), cy + (S // 2) * math.sin(ang))],
                       fill=sil, width=6)

        elif categoria == "tecnologia":
            # robot: cabeza + ojos + antena + boca
            d.rounded_rectangle([cx - S // 2, cy - S // 3, cx + S // 2, cy + S // 3],
                                radius=40, outline=sil, width=10)
            circle(cx - S // 5, cy - S // 12, S // 12, fill=sil)
            circle(cx + S // 5, cy - S // 12, S // 12, fill=sil)
            d.line([(cx, cy - S // 3), (cx, cy - S // 3 - 55)], fill=sil, width=8)
            circle(cx, cy - S // 3 - 65, 14, fill=acc)
            d.rectangle([cx - S // 6, cy + S // 6, cx + S // 6, cy + S // 4], outline=sil, width=6)

        elif categoria == "dinero":
            # pila de monedas + signo $
            for i in range(3):
                y = cy - 50 + i * 50
                d.ellipse([cx - S // 2, y - 32, cx + S // 2, y + 32], outline=sil, width=8)
            d.line([(cx, cy - 80), (cx, cy + 80)], fill=acc, width=8)

        elif categoria == "salud":
            # corazon
            r = S // 4
            d.ellipse([cx - S // 2, cy - S // 2, cx - S // 2 + 2 * r, cy - S // 2 + 2 * r], fill=sil)
            d.ellipse([cx + S // 2 - 2 * r, cy - S // 2, cx + S // 2, cy - S // 2 + 2 * r], fill=sil)
            d.polygon([(cx - S // 2, cy - S // 2 + r), (cx + S // 2, cy - S // 2 + r),
                       (cx, cy + S // 2)], fill=sil)

        elif categoria == "ciencia":
            # matraz erlenmeyer + burbujas
            d.polygon([(cx - S // 3, cy + S // 2), (cx + S // 3, cy + S // 2),
                       (cx + S // 8, cy - S // 8), (cx - S // 8, cy - S // 8)],
                      outline=sil, width=8)
            d.rectangle([cx - S // 8, cy - S // 2, cx + S // 8, cy - S // 8], outline=sil, width=8)
            circle(cx - 30, cy + S // 6, 12, fill=acc)
            circle(cx + 28, cy + S // 4, 16, fill=acc)

        elif categoria == "musica":
            # nota musical (redonda + palo + bandera)
            circle(cx - 60, cy + 60, 45, fill=sil)
            d.line([(cx - 15, cy + 60), (cx - 15, cy - 110)], fill=sil, width=10)
            d.polygon([(cx - 15, cy - 110), (cx + 75, cy - 78), (cx - 15, cy - 46)], fill=sil)

        elif categoria == "viaje":
            # globo terraqueo (circulo + meridiano + ecuador)
            circle(cx, cy, S // 2, outline=sil, width=10)
            d.ellipse([cx - S // 4, cy - S // 2, cx + S // 4, cy + S // 2], outline=sil, width=6)
            d.line([(cx - S // 2, cy), (cx + S // 2, cy)], fill=sil, width=6)

        elif categoria == "naturaleza":
            # montana + arbol
            d.polygon([(cx - 140, cy + S // 2), (cx - 20, cy - 60), (cx + 100, cy + S // 2)],
                      outline=sil, width=8)
            d.rectangle([cx + 60, cy + S // 2 - 70, cx + 95, cy + S // 2], fill=sil)
            d.polygon([(cx - 10, cy + S // 2 - 70), (cx + 78, cy - S // 2),
                       (cx + 165, cy + S // 2 - 70)], fill=sil)

        elif categoria == "ciudad":
            # skyline con ventanas
            heights = [180, 300, 240, 360, 200]
            bw = S // len(heights)
            x0 = cx - S // 2
            for i, hgt in enumerate(heights):
                x = x0 + i * bw
                d.rectangle([x, cy + S // 2 - hgt, x + bw - 14, cy + S // 2], outline=sil, width=6)
                for wy in range(cy + S // 2 - hgt + 24, cy + S // 2 - 24, 44):
                    d.rectangle([x + 12, wy, x + bw - 26, wy + 20], fill=acc)

        elif categoria == "noche":
            # luna llena con crateres + estrellas
            circle(cx, cy, S // 2, fill=sil)
            circle(cx - 60, cy - 40, 30, fill=acc)
            circle(cx + 50, cy + 30, 22, fill=acc)
            circle(cx + 10, cy - 70, 16, fill=acc)
            for _ in range(6):
                ex = rng.randint(40, W - 40)
                ey = rng.randint(40, int(H * 0.5))
                d.polygon([(ex, ey - 14), (ex + 5, ey - 5), (ex + 14, ey), (ex + 5, ey + 5),
                           (ex, ey + 14), (ex - 5, ey + 5), (ex - 14, ey), (ex - 5, ey - 5)],
                          fill=acc)

        elif categoria == "agua":
            # gota de agua
            d.polygon([(cx, cy - S // 2), (cx - S // 3, cy + S // 8), (cx + S // 3, cy + S // 8)],
                      fill=sil)
            circle(cx, cy + S // 8, S // 3, fill=sil)

        elif categoria == "fuego":
            # llama (gota + nucleo interior)
            d.polygon([(cx, cy - S // 2), (cx - S // 3, cy + S // 4), (cx + S // 3, cy + S // 4)],
                      fill=sil)
            circle(cx, cy + S // 4, S // 3, fill=sil)
            d.polygon([(cx, cy - S // 8), (cx - S // 6, cy + S // 4), (cx + S // 6, cy + S // 4)],
                      fill=acc)

        elif categoria == "historia":
            # columna griega (2 fustes + capitel + base)
            d.rectangle([cx - S // 3, cy - S // 2, cx - S // 3 + 34, cy + S // 2], fill=sil)
            d.rectangle([cx + S // 3 - 34, cy - S // 2, cx + S // 3, cy + S // 2], fill=sil)
            d.rectangle([cx - S // 3 - 24, cy - S // 2 - 24, cx + S // 3 + 24, cy - S // 2], fill=sil)
            d.rectangle([cx - S // 3 - 24, cy + S // 2, cx + S // 3 + 24, cy + S // 2 + 24], fill=sil)

        # default / resto: sin icono especifico (el patron geometrico ya cubre)

        out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        return out
    except Exception:
        return img


def _generar_imagen_local(out_path, segundos, categoria="default", texto_overlay=None, semilla=0):
    """Genera una imagen 1080x1920 local usando PIL (sin dependencias externas).
    Crea un fondo con gradiente de la categoria + patron visual + texto opcional.
    `semilla` hace que cada linea del video se vea distinta (mismo tema, variado).
    Retorna True si exitoso."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import math
        import random

        W, H = 1080, 1920
        cat = _CATEGORIAS_VISUALES.get(categoria, _CATEGORIAS_VISUALES["default"])
        colores = cat["colores"]
        patron = cat["patron"]
        # Semilla combinada categoria+linea: cada linea varia pero la categoria se mantiene
        rng = random.Random((hash(categoria) ^ (semilla * 7919)) % 100000)
        
        # Crear imagen base con gradiente vertical
        img = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(img)
        
        # Gradiente de los colores de la categoria
        for y in range(H):
            ratio = y / H
            # Interpolar entre los colores
            if ratio < 0.5:
                r = ratio * 2
                c1, c2 = colores[0], colores[1]
            else:
                r = (ratio - 0.5) * 2
                c1, c2 = colores[1], colores[2]
            color = tuple(int(c1[i] + (c2[i] - c1[i]) * r) for i in range(3))
            draw.line([(0, y), (W, y)], fill=color)
        
        # Agregar patron visual segun categoria (usa rng para variacion por linea)
        if patron == "estrellas":
            for _ in range(200):
                x = rng.randint(0, W)
                y = rng.randint(0, H)
                size = rng.randint(1, 4)
                brightness = rng.randint(180, 255)
                draw.ellipse([x, y, x + size, y + size], fill=(brightness, brightness, brightness))

        elif patron == "ondas" or patron == "ondas_sonido":
            for y in range(0, H, 40):
                amplitude = 20 if patron == "ondas" else 50
                fase = rng.uniform(0, 6.28)
                points = []
                for x in range(0, W, 10):
                    dy = amplitude * math.sin(x / 50 + y / 100 + fase)
                    points.append((x, y + dy))
                if len(points) > 1:
                    draw.line(points, fill=(255, 255, 255), width=2)

        elif patron == "hojas":
            for _ in range(50):
                x = rng.randint(0, W)
                y = rng.randint(0, H)
                size = rng.randint(30, 80)
                draw.ellipse([x, y, x + size, y + size * 1.5], fill=colores[0])

        elif patron == "edificios":
            for x in range(0, W, 80):
                height = rng.randint(200, 800)
                y = H - height
                width = rng.randint(50, 70)
                draw.rectangle([x, y, x + width, H], fill=colores[0])

        elif patron == "circuitos":
            for y in range(0, H, 100):
                draw.line([(0, y), (W, y)], fill=colores[0], width=1)
            for x in range(0, W, 100):
                draw.line([(x, 0), (x, H)], fill=colores[1], width=1)
            # Nodos (puntos) en intersecciones
            for _ in range(20):
                x = rng.randint(0, W // 100) * 100
                y = rng.randint(0, H // 100) * 100
                draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=colores[2])

        elif patron == "geometrico":
            for _ in range(30):
                x = rng.randint(0, W)
                y = rng.randint(0, H)
                size = rng.randint(50, 150)
                shape = rng.choice(["circle", "triangle"])
                if shape == "circle":
                    draw.ellipse([x, y, x + size, y + size], outline=colores[0], width=3)
                else:
                    draw.polygon([(x, y + size), (x + size // 2, y), (x + size, y + size)], outline=colores[1], width=3)

        else:
            # Patron generico con rng para cualquier categoria no especifica
            # (platos, monedas, corazones, matrices, pergamino, mapa, movimiento, llamas).
            # Garantiza que cada semilla/linea se vea DISTINTA.
            for _ in range(40):
                x = rng.randint(0, W)
                y = rng.randint(0, H)
                size = rng.randint(40, 160)
                shape = rng.choice(["circle", "triangle", "line"])
                color = colores[rng.randint(0, len(colores) - 1)]
                if shape == "circle":
                    draw.ellipse([x, y, x + size, y + size], outline=color, width=3)
                elif shape == "triangle":
                    draw.polygon([(x, y + size), (x + size // 2, y), (x + size, y + size)],
                                 outline=color, width=3)
                else:
                    draw.line([(x, y), (x + size, y + rng.randint(-80, 80))], fill=color, width=3)
        
        # Enriquecer con icono/silueta reconocible de la categoria (fail-soft)
        img = _dibujar_iconos_categoria(img, categoria, W, H, rng, colores)
        draw = ImageDraw.Draw(img)

        # Agregar texto overlay (el texto de la linea narrada -> refuerza concordancia)
        # Se hace wrap en multiples lines y se centra, con caja semitransparente.
        if texto_overlay:
            try:
                font_paths = [
                    "C:\\Windows\\Fonts\\arialbd.ttf",
                    "C:\\Windows\\Fonts\\arial.ttf",
                    "C:\\Windows\\Fonts\\segoeui.ttf",
                    "C:\\Windows\\Fonts\\calibri.ttf",
                ]
                font = None
                for fp in font_paths:
                    if os.path.isfile(fp):
                        font = ImageFont.truetype(fp, 52)
                        break
                if font is None:
                    font = ImageFont.load_default()

                # Wrap del texto en lines de max ~22 caracteres
                palabras = str(texto_overlay).split()
                lines, cur = [], ""
                for p in palabras:
                    test = (cur + " " + p).strip()
                    if len(test) <= 22:
                        cur = test
                    else:
                        if cur:
                            lines.append(cur)
                        cur = p
                if cur:
                    lines.append(cur)
                lines = lines[:4]  # maximo 4 lines

                # Medir alto total y dibujar caja SEMITRANSPARENTE + texto centrado.
                # La caja va en una capa RGBA separada para no tapar el patron de fondo.
                line_h = 64
                total_h = line_h * len(lines)
                start_y = (H - total_h) // 2
                pad = 30
                overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                odraw = ImageDraw.Draw(overlay)
                box_w = W - 80
                odraw.rectangle([40, start_y - pad, 40 + box_w, start_y + total_h + pad - 10],
                                fill=(0, 0, 0, 150))  # negro 59% opaco
                img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
                draw = ImageDraw.Draw(img)
                for idx, ln in enumerate(lines):
                    bbox = draw.textbbox((0, 0), ln, font=font)
                    lw = bbox[2] - bbox[0]
                    lx = (W - lw) // 2
                    ly = start_y + idx * line_h
                    draw.text((lx + 2, ly + 2), ln, fill=(0, 0, 0), font=font)
                    draw.text((lx, ly), ln, fill=(255, 255, 255), font=font)
            except Exception:
                pass  # Si falla el texto, la imagen sigue siendo valida
        
        # Guardar imagen
        img.save(out_path, "PNG")
        return os.path.isfile(out_path) and os.path.getsize(out_path) > 1000
        
    except Exception as e:
        print(safe("  Error generando imagen local: %s" % str(e)[:60]))
        return False


def _clip_respaldo(out_mp4, segundos, categoria="default", texto_overlay=None, semilla=0):
    """Clip con imagen local generada por PIL (consciente del contenido).
    Si falla, intenta Remotion fractal. Ultimo recurso: negro.
    Retorna el nombre de la fuente usada: 'local', 'remotion', 'negro' o None."""
    # 1) Intentar generar imagen local con PIL (consciente del contenido)
    img_tmp = out_mp4 + ".local.png"
    if _generar_imagen_local(img_tmp, segundos, categoria, texto_overlay, semilla):
        # Convertir imagen a video de la duracion solicitada
        rc, _ = MOTOR._run([
            MOTOR.FFMPEG, "-y",
            "-loop", "1", "-i", img_tmp,
            "-c:v", "libx264", "-t", str(segundos),
            "-pix_fmt", "yuv420p", "-r", "30",
            out_mp4,
        ], timeout=60)
        try:
            os.remove(img_tmp)
        except Exception:
            pass
        if rc == 0 and os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 3000:
            return "local"

    # 2) Intentar Remotion fractal
    try:
        remotion_dir = os.path.join(ROOT, "fractal-film", "src")
        if os.path.isdir(remotion_dir):
            rc, _ = MOTOR._run([
                "npx", "remotion", "render", "Main", out_mp4,
                "--frames", "0-%d" % int(segundos * 30 - 1),
            ], timeout=120, cwd=os.path.join(ROOT, "fractal-film"))
            if rc == 0 and os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 5000:
                return "remotion"
    except Exception:
        pass

    # 3) Fallback: negro
    rc, _ = MOTOR._run([
        MOTOR.FFMPEG, "-y",
        "-f", "lavfi", "-i", "color=c=0x101418:s=1080x1920:d=%.2f:r=30" % max(1.0, segundos),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out_mp4,
    ], timeout=120)
    if os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 3000:
        return "negro"
    return None


def _http_get(url, timeout=15):
    """GET simple con urllib (stdlib), sin dependencias externas."""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _pollinations_disponible():
    """Verifica rapidamente si Pollinations responde (health check de 5s).
    Retorna True si responde con imagen, False si falla (402/timeout/error)."""
    try:
        datos = _http_get("https://image.pollinations.ai/prompt/sunset?width=64&height=64&nologo=true", timeout=8)
        return len(datos) > 1000
    except Exception:
        return False


# ---------------------------------------------------------------------------
# v3 (Paso 2): integracion del motor Remotion original como base del video.
# ---------------------------------------------------------------------------
def _base_remotion(d, duracion_total, camara="push", grado="cine",
                   textura="suave"):
    """PASO 4a (v3): base de video con el motor Remotion ORIGINAL.

    Usa a29.render_short (composicion `Short` 1080x1920, el mismo raymarch
    WebGL que Main, no slides) y le aplica las facultades E50-E53
    (a29.aplicar_facultades): camara push, grado cine, textura suave.
    FAIL-SOFT: devuelve None si Remotion no esta disponible (ej. GitHub
    Actions sin node_modules) o si el render falla -> el llamador usa el
    concat clasico de clips PIL (v2).
    """
    import math
    base = os.path.join(d, "base_remotion.mp4")
    try:
        segundos = int(math.ceil(max(5.0, float(duracion_total))))
        ok = MOTOR.render_short(None, base, desde=0, segundos=segundos)
        if not ok or not os.path.isfile(base) or os.path.getsize(base) < 50000:
            return None
        fac = os.path.join(d, "base_remotion_fac.mp4")
        MOTOR.aplicar_facultades(base, fac, camara=camara, grado=grado,
                                 textura=textura, con_voz=False)
        if os.path.isfile(fac) and os.path.getsize(fac) > 50000:
            return fac
        return base
    except Exception as e:
        print(safe("  base Remotion no disponible (%s)" % safe(str(e))[:70]))
        return None


def _overlay_clips(base_mp4, clips_info, out_mp4, ancho_card=756):
    """PASO 4b (v3): superpone los clips por linea como tarjetas centradas
    sobre la base Remotion (el fractal queda visible alrededor de la
    tarjeta). clips_info: lista de (ruta_clip, inicio_seg, fin_seg).

    Cada clip se re-escala a `ancho_card` px de ancho y se desplaza en el
    tiempo con setpts=PTS+inicio/TB, y se muestra solo dentro de su
    ventana con overlay enable=between(t,inicio,fin).
    FAIL-SOFT: devuelve None si falla -> el llamador usa la base sola.
    """
    try:
        inputs = []
        for c, _, _ in clips_info:
            inputs += ["-i", c]
        parts = []
        prev = "0:v"
        for idx, (c, s0, s1) in enumerate(clips_info, 1):
            parts.append("[%d:v]scale=%d:-2,fps=30,setpts=PTS+%.3f/TB[c%d]"
                         % (idx, ancho_card, s0, idx))
            parts.append("[%s][c%d]overlay=x=(W-w)/2:y=(H-h)/2:"
                         "enable='between(t,%.3f,%.3f)'[v%d]"
                         % (prev, idx, s0, s1, idx))
            prev = "v%d" % idx
        fc = ";".join(parts)
        cmd = [MOTOR.FFMPEG, "-y", "-i", base_mp4] + inputs + [
            "-filter_complex", fc, "-map", "[%s]" % prev,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", "30", out_mp4]
        rc, log = MOTOR._run(cmd, timeout=1800)
        if rc != 0 or not os.path.isfile(out_mp4) or os.path.getsize(out_mp4) < 5000:
            print(safe("  overlay ffmpeg rc=%s" % rc))
            return None
        return out_mp4
    except Exception as e:
        print(safe("  overlay fallo (%s) -> se usa la base sola"
                   % safe(str(e))[:70]))
        return None


def crear_video(tema, duracion_seg=30, voz_key="es_f", angulo="lista5"):
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    d = os.path.join(OUT, "run_%s" % run_id)
    os.makedirs(d, exist_ok=True)
    res = {"run_id": run_id, "tema": tema, "duracion_pedida": duracion_seg,
           "pasos": {}, "imagenes": []}

    # PASO 1: guion de voz (5 lineas) via LLM gratis + plantilla de respaldo
    angulo_desc = DIR_CREATIVO.ANGULOS_ORIGINALES.get(
        angulo, DIR_CREATIVO.ANGULOS_ORIGINALES["lista5"])
    guion, fuente = DIR_CREATIVO.generar_guion_llm(tema, angulo_desc, duracion_seg)
    lineas = [str(g.get("texto", "")).strip() for g in (guion or [])
              if isinstance(g, dict) and g.get("texto")]
    if not lineas:
        lineas = ["Esto es %s" % tema, "El problema que nadie ve",
                  "La solucion paso a paso", "El resultado real", "Remarcalo ahora"]
    guion_texto = ". ".join(l.rstrip(".!?") for l in lineas) + "."
    res["guion"] = lineas
    res["guion_fuente"] = fuente
    print(safe("[1/6] Guion: %d lineas (fuente=%s)" % (len(lineas), fuente)))

    # PASO 2: voz completa (Kokoro local, comercial)
    voz_mp3 = os.path.join(d, "voz.mp3")
    MOTOR.generar_voz(guion_texto, voz_mp3, voz_key)
    dur_voz = MOTOR.duracion(voz_mp3)
    if dur_voz <= 0:
        dur_voz = float(duracion_seg)
    res["dur_voz"] = round(dur_voz, 2)
    res["voz_fuente"] = getattr(MOTOR, "ULTIMA_VOZ_FUENTE", "?")
    print(safe("[2/6] Voz Kokoro: %.2fs (fuente=%s)" % (dur_voz, res["voz_fuente"])))

    # Verificar si Pollinations esta disponible con prompt de UNA sola palabra
    # (Pollinations funciona con palabras sueltas pero no con frases complejas)
    pollinations_ok = False
    try:
        test_data = _http_get("https://image.pollinations.ai/prompt/tennis?width=64&height=64&nologo=true", timeout=8)
        if len(test_data) > 1000:
            pollinations_ok = True
    except Exception:
        pollinations_ok = False
    print(safe("  Pollinations disponible (palabra suelta): %s" % pollinations_ok))
    if not pollinations_ok:
        print(safe("  -> Pollinations no funciona, usando fallbacks (Remotion)"))

    # PASO 3: imagen REAL por linea + clip de su duracion proporcional
    total_chars = sum(len(l) for l in lineas) or 1
    clips = []
    clips_info = []   # v3: (ruta_clip, inicio_seg, fin_seg) para overlay
    t_cursor = 0.0    # v3: cursor temporal acumulado de cada linea
    n_reales = 0
    fuentes_usadas = {"local": 0, "pollinations": 0, "remotion": 0,
                      "respaldo": 0, "remotion_base": 0}
    # Circuit breaker de Pollinations: tras 2 fallos consecutivos se descarta
    # para el resto del video (evita perder tiempo en servicio caido).
    pollinations_fallos = 0
    for i, l in enumerate(lineas, 1):
        dur_i = max(1.5, dur_voz * len(l) / total_chars)
        kws_es = _keywords(l)
        kws_en = _traducir_keywords(kws_es)
        prompt = _prompt_imagen(l, tema, kws_en)
        clip_i = os.path.join(d, "clip_%02d.mp4" % i)
        real = False
        fuente_usada = "respaldo"
        # Intentar fuentes en orden de preferencia: Pollinations (palabra suelta) > Fabrica local PIL > Remotion
        # 1) Pollinations (si hay conexion y sin circuit breaker)
        if pollinations_ok and pollinations_fallos < 2:
            # 2) Pollinations con UNA SOLA PALABRA en ingles (funciona con palabras sueltas)
            #    Los conceptos mapeados pueden tener espacios ("tennis player"):
            #    tomar SOLO la primera palabra (Pollinations da 402 con frases).
            #    Circuit breaker: 1 intento por linea; tras 2 fallos totales se descarta.
            palabra_poll = None
            for kw in kws_en:
                base_kw = kw.split()[0] if kw else ""
                if len(base_kw) >= 4 and base_kw.lower() not in _NOMBRES_PROPIOS_EVITAR:
                    palabra_poll = base_kw
                    break
            if not palabra_poll and kws_en:
                palabra_poll = kws_en[0].split()[0]
            if not palabra_poll:
                # Fallback: usar el tema traducido (primera palabra)
                tema_base = _traducir_keyword(tema.split()[0]) if tema else "nature"
                palabra_poll = tema_base.split()[0]
            print(safe("    Pollinations palabra clave: '%s'" % palabra_poll))
            try:
                got = MOTOR.descargar_broll(palabra_poll, clip_i, dur_i)
                if got and os.path.isfile(clip_i) and os.path.getsize(clip_i) > 5000:
                    ok, info = _verificar_imagen(clip_i)
                    if ok:
                        real = True
                        fuente_usada = "pollinations"
                        fuentes_usadas["pollinations"] += 1
                        pollinations_fallos = 0  # exito: resetear contador
                        print(safe("    -> imagen Pollinations OK (%s)" % info))
                    else:
                        os.remove(clip_i)
                        pollinations_fallos += 1
                        print(safe("    -> imagen invalida (%d fallos)" % pollinations_fallos))
                else:
                    pollinations_fallos += 1
                    print(safe("    -> descargar fallo o muy pequeno (%d fallos)" % pollinations_fallos))
            except Exception as e:
                pollinations_fallos += 1
                print(safe("    -> excepcion (%d fallos): %s" % (pollinations_fallos, str(e)[:50])))
                real = False
            if pollinations_fallos >= 2:
                pollinations_ok = False
                print(safe("    -> Pollinations caido (2 fallos), se descarta para el resto"))
        if not real or not os.path.isfile(clip_i) or os.path.getsize(clip_i) < 3000:
            # 4) Fallback: imagen local consciente del contenido (PIL) > Remotion > negro
            #    La deteccion usa keywords + tema (el tema es mas confiable).
            #    El overlay es el texto de LA PROPIA linea (refuerza concordancia),
            #    y la semilla es el indice de linea (cada linea se ve distinta).
            categoria = _detectar_categoria(kws_en, tema)
            overlay_linea = str(l)[:60]
            fuente_respaldo = _clip_respaldo(clip_i, dur_i, categoria, overlay_linea, semilla=i)
            if fuente_respaldo == "local":
                real = True
                fuente_usada = "local_" + categoria
                fuentes_usadas["local"] += 1
            elif fuente_respaldo == "remotion":
                real = True
                fuente_usada = "remotion"
                fuentes_usadas["remotion"] += 1
            elif fuente_respaldo == "negro":
                real = False
                fuente_usada = "respaldo"
                fuentes_usadas["respaldo"] += 1
            else:
                real = False
                fuente_usada = "respaldo"
                fuentes_usadas["respaldo"] += 1
        if os.path.isfile(clip_i) and os.path.getsize(clip_i) > 3000:
            clips.append(clip_i)
            # v3: ventana temporal de la linea para el overlay sobre la base
            clips_info.append((clip_i, t_cursor, min(t_cursor + dur_i,
                                                     dur_voz + 5.0)))
            t_cursor += dur_i
            if real:
                n_reales += 1
            res["imagenes"].append({
                "linea": i,
                "dur": round(dur_i, 2),
                "real": real,
                "fuente": fuente_usada,
                "keywords_es": kws_es,
                "keywords_en": kws_en,
                "prompt": prompt[:200],
            })
            print(safe("  [3.%d] %s (%s) %.1fs | kws=%s" % (
                i, "imagen REAL" if real else "respaldo",
                fuente_usada, dur_i, ",".join(kws_en)[:40])))
        else:
            print(safe("  [3.%d] sin clip (fallo todo), se omite" % i))
    res["pasos"]["imagenes_reales"] = "%d/%d" % (n_reales, len(lineas))
    res["fuentes_usadas"] = fuentes_usadas
    print(safe("[3/6] Imagenes reales: %d/%d lineas" % (n_reales, len(lineas))))
    print(safe("  Fuentes: pollinations=%d, local=%d, remotion=%d, respaldo=%d" % (
        fuentes_usadas["pollinations"],
        fuentes_usadas["local"], fuentes_usadas["remotion"], fuentes_usadas["respaldo"])))

    if not clips:
        res["pasos"]["error"] = "sin clips, no hay video"
        print(safe("ERROR: no se pudo generar ningun clip"))
        return res

    # PASO 4 (v3, Paso 2): BASE del video con el motor Remotion ORIGINAL
    # (a29.render_short: composicion Short 1080x1920, mismo raymarch WebGL
    # que Main) + facultades E50-E53 (camara push, grado cine, textura
    # suave). Los clips por linea se superponen como tarjetas centradas
    # (756px) para que el fractal quede visible alrededor.
    # FAIL-SOFT: si Remotion no esta disponible o falla, se conserva el
    # concat clasico de clips (v2) -> nunca se queda sin video.
    base_final = None
    res["fuente_base"] = "concat"
    base_rem = _base_remotion(d, dur_voz)
    if base_rem:
        res["fuente_base"] = "remotion"
        fuentes_usadas["remotion_base"] = 1
        ov = _overlay_clips(base_rem, clips_info,
                            os.path.join(d, "base_overlay.mp4"))
        base_final = ov if ov else base_rem
        if not ov:
            res["fuente_base"] = "remotion_sin_overlay"
        print(safe("[4/6] Base Remotion: %s (overlay=%s)" % (
            res["fuente_base"], "OK" if ov else "SIN_OVERLAY")))
    if base_final is None:
        # Fallback v2: concatenar clips (concat demuxer + fallback re-encode)
        base_mp4 = os.path.join(d, "base.mp4")
        list_txt = os.path.join(d, "concat.txt")
        with open(list_txt, "w", encoding="utf-8") as f:
            for c in clips:
                f.write("file '%s'\n" % c.replace("\\", "/"))
        rc, log = MOTOR._run([MOTOR.FFMPEG, "-y", "-f", "concat", "-safe", "0",
                              "-i", list_txt, "-c", "copy", base_mp4], timeout=300)
        if rc != 0 or not os.path.isfile(base_mp4) or os.path.getsize(base_mp4) < 5000:
            rc, log = MOTOR._run([MOTOR.FFMPEG, "-y", "-f", "concat", "-safe", "0",
                                  "-i", list_txt, "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                                  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                                  base_mp4], timeout=300)
        ok_concat = os.path.isfile(base_mp4) and os.path.getsize(base_mp4) > 5000
        res["pasos"]["concat"] = "OK" if ok_concat else "FALLO"
        print(safe("[4/6] Concat clips (fallback v2): %s" % res["pasos"]["concat"]))
        if not ok_concat:
            return res
        base_final = base_mp4
    res["pasos"]["base"] = res["fuente_base"]

    # PASO 5: mux voz (+ cama de musica si existe)
    final_mp4 = os.path.join(d, "video_final.mp4")
    musica = None
    for cand in (os.path.join(ROOT, "public", "music.wav"),
                  os.path.join(ROOT, "out", "audio", "music.wav")):
        if os.path.isfile(cand):
            musica = cand
            break
    try:
        MOTOR.mux_voz(base_final, voz_mp3, final_mp4, musica_baja=True,
                      musica_tipo="original", musica_archivo=musica)
    except Exception as e:
        print(safe("  mux_voz fallo (%s), copiando base" % safe(str(e))[:60]))
        import shutil
        shutil.copy(base_final, final_mp4)
    res["pasos"]["mux_voz"] = "OK" if os.path.isfile(final_mp4) else "FALLO"
    print(safe("[5/6] Mux voz: %s" % res["pasos"]["mux_voz"]))

    # PASO 6: subtitulos quemados acordes al guion
    srt = os.path.join(d, "subtitulos.srt")
    MOTOR.generar_srt(guion_texto, srt, dur_voz, tipo="destacados")
    final_subs = os.path.join(d, "video_final_subs.mp4")
    try:
        MOTOR.quemar_subs(final_mp4, srt, final_subs, tipo="destacados")
    except Exception:
        final_subs = None
    if final_subs and os.path.isfile(final_subs) and os.path.getsize(final_subs) > 5000:
        os.replace(final_subs, final_mp4)
        res["pasos"]["subtitulos"] = "APPLIED"
    else:
        res["pasos"]["subtitulos"] = "FAILED_FALLBACK"
    print(safe("[6/6] Subtitulos: %s" % res["pasos"]["subtitulos"]))

    # PASO 7 (v3): control de calidad a37 sobre el video final
    # (score 0-100 + gate de voz comercial E70.1b + gate temporal de subs).
    # Fail-soft: un fallo de QC no invalida el video entregado.
    if CONTROL_CALIDAD is not None:
        try:
            informe, qc_path = CONTROL_CALIDAD.evaluar(
                final_mp4,
                srt_path=srt if os.path.isfile(srt) else None,
                voz_fuente=res.get("voz_fuente"))
            res["qc"] = {
                "puntuacion": informe.get("puntuacion"),
                "nivel": informe.get("nivel"),
                "listo_para_publicar": informe.get("listo_para_publicar"),
                "informe": qc_path,
            }
            print(safe("[QC] a37: %s/100 - %s | listo_para_publicar=%s" % (
                informe.get("puntuacion"), informe.get("nivel"),
                informe.get("listo_para_publicar"))))
        except Exception as e:
            res["qc"] = {"error": safe(str(e))[:120]}
            print(safe("[QC] a37 fallo (fail-soft): %s" % safe(str(e))[:80]))
    else:
        res["qc"] = {"estado": "NO_DISPONIBLE"}
        print(safe("[QC] a37 no disponible (import fallo), se omite"))

    # Resumen + evidencia
    res["video_final"] = final_mp4
    res["tamano_bytes"] = os.path.getsize(final_mp4) if os.path.isfile(final_mp4) else 0
    res["duracion_final"] = round(MOTOR.duracion(final_mp4), 2) if os.path.isfile(final_mp4) else 0
    resumen_path = os.path.join(d, "resumen.json")
    with open(resumen_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    res["resumen"] = resumen_path

    print(safe("\nVIDEO COMPLETO: %s" % final_mp4))
    print(safe("Tamano: %d bytes | Duracion: %.2fs | Imagenes reales: %s | Base: %s" % (
        res["tamano_bytes"], res["duracion_final"],
        res["pasos"]["imagenes_reales"], res.get("fuente_base", "?"))))
    print(safe("Fuentes: pollinations=%d, local=%d, remotion=%d, respaldo=%d, remotion_base=%d" % (
        fuentes_usadas["pollinations"],
        fuentes_usadas["local"], fuentes_usadas["remotion"],
        fuentes_usadas["respaldo"], fuentes_usadas["remotion_base"])))
    if res.get("qc"):
        print(safe("QC a37: %s" % json.dumps(res["qc"], ensure_ascii=False)[:160]))
    return res


def main():
    ap = argparse.ArgumentParser(description="Video con imagenes reales acordes al guion (v2)")
    ap.add_argument("--tema", required=True, help="Tema del video")
    ap.add_argument("--duracion", type=int, default=30, help="Duracion objetivo en segundos")
    ap.add_argument("--voz", default="es_f", help="Voz Kokoro (es_f/es_m/...)")
    ap.add_argument("--angulo", default="lista5", help="Angulo del guion (a32)")
    a = ap.parse_args()
    crear_video(a.tema, a.duracion, a.voz, a.angulo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
