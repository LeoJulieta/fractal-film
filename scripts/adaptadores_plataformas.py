"""
ADAPTADORES DE PLATAFORMAS — Interfaz para integración con credenciales propias
===============================================================================
ESTOS ADAPTADORES REQUIEREN QUE TÚ CONFIGURES TUS PROPIAS CREDENCIALES.
El asistente de IA NO tiene credenciales ni puede autenticarse en ninguna plataforma.

Cada adaptador define la interfaz. Tú debes:
  1. Crear tu cuenta en la plataforma con tu identidad real.
  2. Obtener tus propias API keys o credenciales de la plataforma.
  3. Configurarlas en este archivo (o en variables de entorno).
  4. Ejecutar los métodos con tu capital y tus cuentas.

Plataformas soportadas (interfaz definida):
  - Clickworker
  - UserTesting
  - Fiverr
  - PromptBase
  - Freecash
  - Toloka
  - Microworkers
  - Amazon MTurk
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone


@dataclass
class Credenciales:
    """Credenciales de usuario — TÚ debes proporcionar estos valores."""
    plataforma: str
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    email: Optional[str] = None
    access_token: Optional[str] = None
    configurado: bool = False

    def esta_configurado(self) -> bool:
        return self.configurado and bool(self.api_key or self.access_token or (self.username and self.password))


@dataclass
class TareaOportunidad:
    """Oportunidad de tarea detectada."""
    plataforma: str
    tipo_tarea: str
    pago_estimado_usd: float
    tiempo_estimado_min: int
    disponible: bool
    url: Optional[str] = None
    requisitos: Optional[List[str]] = None


@dataclass
class ResultadoEjecucion:
    """Resultado de ejecutar una tarea."""
    plataforma: str
    tarea_id: Optional[str]
    exito: bool
    ganancia_usd: Optional[float]
    error: Optional[str]
    timestamp: str
    tx_id: Optional[str] = None


class AdaptadorPlataforma(ABC):
    """Clase base para adaptadores de plataformas."""

    def __init__(self, credenciales: Credenciales):
        self.credenciales = credenciales
        self.historial: list[ResultadoEjecucion] = []

    @abstractmethod
    def autenticar(self) -> bool:
        """Intenta autenticar con las credenciales del usuario."""
        pass

    @abstractmethod
    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        """Escanea tareas disponibles en la plataforma."""
        pass

    @abstractmethod
    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        """Ejecuta una tarea específica."""
        pass

    @abstractmethod
    def retirar_ganancias(self, monto_usd: float) -> bool:
        """Solicita retiro de ganancias."""
        pass

    def registrar_resultado(self, resultado: ResultadoEjecucion):
        self.historial.append(resultado)

    def get_total_ganancias(self) -> float:
        total = 0.0
        for r in self.historial:
            if r.exito and r.ganancia_usd is not None:
                total += r.ganancia_usd
        return total


# =====================================================================
# ADAPTADOR: Clickworker
# =====================================================================
class AdaptadorClickworker(AdaptadorPlataforma):
    """Adaptador para Clickworker. Requiere credenciales propias."""

    def autenticar(self) -> bool:
        if not self.credenciales.esta_configurado():
            print("[AVISO] Clickworker: Credenciales no configuradas.")
            print("        Debes crear cuenta en clickworker.com y configurar API key o usuario/contraseña.")
            return False
        print(f"[INFO] Clickworker: Autenticación simulada para {self.credenciales.username or 'usuario'}.")
        print("[AVISO] Esta es una interfaz. Tú debes ejecutar manualmente en el navegador.")
        return True

    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        print("[INFO] Clickworker: Escaneando tareas disponibles...")
        print("[AVISO] Tú debes entrar a clickworker.com y revisar tareas manualmente.")
        return []

    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        print(f"[INFO] Clickworker: Ejecutar tarea '{oportunidad.tipo_tarea}' manualmente en el navegador.")
        return ResultadoEjecucion(
            plataforma="Clickworker",
            tarea_id=None,
            exito=False,
            ganancia_usd=None,
            error="Ejecución manual requerida por el usuario",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def retirar_ganancias(self, monto_usd: float) -> bool:
        print(f"[INFO] Clickworker: Solicitar retiro de ${monto_usd} USD manualmente en la plataforma.")
        print("[AVISO] Mínimo de retiro: €5 vía PayPal (pagos los miércoles).")
        return False


# =====================================================================
# ADAPTADOR: UserTesting
# =====================================================================
class AdaptadorUserTesting(AdaptadorPlataforma):
    """Adaptador para UserTesting. Requiere credenciales propias."""

    def autenticar(self) -> bool:
        if not self.credenciales.esta_configurado():
            print("[AVISO] UserTesting: Credenciales no configuradas.")
            print("        Debes crear cuenta en usertesting.com y pasar la prueba de ingreso.")
            return False
        return True

    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        print("[INFO] UserTesting: Escaneando pruebas disponibles...")
        print("[AVISO] Tú debes entrar a usertesting.com y revisar pruebas manualmente.")
        return []

    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        print(f"[INFO] UserTesting: Ejecutar prueba '{oportunidad.tipo_tarea}' (15-20 min, grabar pantalla+voz).")
        return ResultadoEjecucion(
            plataforma="UserTesting",
            tarea_id=None,
            exito=False,
            ganancia_usd=None,
            error="Ejecución manual requerida por el usuario",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def retirar_ganancias(self, monto_usd: float) -> bool:
        print(f"[INFO] UserTesting: Retiro de ${monto_usd} USD vía PayPal (5-10 días después de la prueba).")
        return False


# =====================================================================
# ADAPTADOR: Fiverr
# =====================================================================
class AdaptadorFiverr(AdaptadorPlataforma):
    """Adaptador para Fiverr. Requiere credenciales propias."""

    def autenticar(self) -> bool:
        if not self.credenciales.esta_configurado():
            print("[AVISO] Fiverr: Credenciales no configuradas.")
            print("        Debes crear cuenta en fiverr.com como vendedor.")
            return False
        return True

    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        print("[INFO] Fiverr: Revisando pedidos y mensajes...")
        print("[AVISO] Tú debes entrar a fiverr.com y gestionar tus gigs manualmente.")
        return []

    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        print(f"[INFO] Fiverr: Entregar trabajo del gig '{oportunidad.tipo_tarea}' al cliente.")
        return ResultadoEjecucion(
            plataforma="Fiverr",
            tarea_id=None,
            exito=False,
            ganancia_usd=None,
            error="Ejecución manual requerida por el usuario",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def retirar_ganancias(self, monto_usd: float) -> bool:
        print(f"[INFO] Fiverr: Retirar ${monto_usd} USD (mínimo $1) vía PayPal o Fiverr Revenue Card.")
        return False


# =====================================================================
# ADAPTADOR: PromptBase
# =====================================================================
class AdaptadorPromptBase(AdaptadorPlataforma):
    """Adaptador para PromptBase. Requiere credenciales propias."""

    def autenticar(self) -> bool:
        if not self.credenciales.esta_configurado():
            print("[AVISO] PromptBase: Credenciales no configuradas.")
            print("        Debes crear cuenta en promptbase.com como creador y esperar aprobación de prompts.")
            return False
        return True

    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        print("[INFO] PromptBase: Revisando ventas de prompts...")
        print("[AVISO] Tú debes entrar a promptbase.com y gestionar tu tienda manualmente.")
        return []

    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        print(f"[INFO] PromptBase: Gestionar venta de prompt '{oportunidad.tipo_tarea}'.")
        return ResultadoEjecucion(
            plataforma="PromptBase",
            tarea_id=None,
            exito=False,
            ganancia_usd=None,
            error="Ejecución manual requerida por el usuario",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def retirar_ganancias(self, monto_usd: float) -> bool:
        print(f"[INFO] PromptBase: Retirar ${monto_usd} USD vía Stripe (80% de cada venta, 20% comisión plataforma).")
        return False


# =====================================================================
# ADAPTADOR: Freecash
# =====================================================================
class AdaptadorFreecash(AdaptadorPlataforma):
    """Adaptador para Freecash. Requiere credenciales propias."""

    def autenticar(self) -> bool:
        if not self.credenciales.esta_configurado():
            print("[AVISO] Freecash: Credenciales no configuradas.")
            print("        Debes crear cuenta en freecash.com.")
            return False
        return True

    def escanear_oportunidades(self) -> list[TareaOportunidad]:
        print("[INFO] Freecash: Escaneando encuestas y ofertas...")
        print("[AVISO] Tú debes entrar a freecash.com y completar tareas manualmente.")
        return []

    def ejecutar_tarea(self, oportunidad: TareaOportunidad) -> ResultadoEjecucion:
        print(f"[INFO] Freecash: Completar tarea '{oportunidad.tipo_tarea}' manualmente.")
        return ResultadoEjecucion(
            plataforma="Freecash",
            tarea_id=None,
            exito=False,
            ganancia_usd=None,
            error="Ejecución manual requerida por el usuario",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def retirar_ganancias(self, monto_usd: float) -> bool:
        print(f"[INFO] Freecash: Retirar ${monto_usd} USD vía USDT/USDC/PayPal.")
        return False


# =====================================================================
# FÁBRICA DE ADAPTADORES
# =====================================================================
ADAPTADORES_DISPONIBLES = {
    "clickworker": AdaptadorClickworker,
    "usertesting": AdaptadorUserTesting,
    "fiverr": AdaptadorFiverr,
    "promptbase": AdaptadorPromptBase,
    "freecash": AdaptadorFreecash,
    "toloka": AdaptadorClickworker,  # Placeholder, interfaz similar
    "microworkers": AdaptadorClickworker,  # Placeholder
    "amazon_mturk": AdaptadorClickworker,  # Placeholder
}


def crear_adaptador(plataforma: str, credenciales: Credenciales) -> Optional[AdaptadorPlataforma]:
    """Crea un adaptador para la plataforma especificada."""
    clave = plataforma.lower()
    if clave not in ADAPTADORES_DISPONIBLES:
        print(f"[ERROR] Plataforma '{plataforma}' no soportada.")
        print(f"Plataformas disponibles: {', '.join(ADAPTADORES_DISPONIBLES.keys())}")
        return None
    return ADAPTADORES_DISPONIBLES[clave](credenciales)


def configurar_credenciales_interactivo(plataforma: str) -> Credenciales:
    """Pide al usuario que configure sus credenciales para una plataforma."""
    print(f"\n{'=' * 60}")
    print(f"CONFIGURACIÓN DE CREDENCIALES — {plataforma.upper()}")
    print(f"{'=' * 60}")
    print("AVISO: Tú debes proporcionar tus propias credenciales.")
    print("El asistente de IA NO tiene credenciales ni puede obtenerlas.")
    print()

    api_key = input(f"API Key de {plataforma} (o presiona Enter para saltar): ").strip() or None
    username = input(f"Usuario de {plataforma} (o presiona Enter para saltar): ").strip() or None
    password = input(f"Contraseña de {plataforma} (o presiona Enter para saltar): ").strip() or None
    access_token = input(f"Access Token de {plataforma} (o presiona Enter para saltar): ").strip() or None

    configurado = bool(api_key or access_token or (username and password))

    creds = Credenciales(
        plataforma=plataforma,
        api_key=api_key,
        username=username,
        password=password,
        access_token=access_token,
        configurado=configurado,
    )

    if configurado:
        print(f"[OK] Credenciales configuradas para {plataforma}.")
    else:
        print(f"[AVISO] No se configuraron credenciales para {plataforma}. El adaptador funcionará en modo simulado.")

    return creds


if __name__ == "__main__":
    print("Adaptadores de plataformas cargados.")
    print("Uso: from scripts.adaptadores_plataformas import crear_adaptador, Credenciales")
    print("Ejemplo: adaptador = crear_adaptador('clickworker', Credenciales(plataforma='clickworker', api_key='TU_KEY'))")