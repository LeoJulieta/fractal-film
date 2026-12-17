# INFORME FASE L — DESCUBRIMIENTO DE CAPACIDAD REAL Y WORKERS GRATUITOS

**Fecha:** 2026-11-27  
**Alcance:** Investigación, comparación, análisis y diseño únicamente.  
**Límites:** No instalación, no descarga, no ejecución remota, no credenciales, no modificación de checkout, sin push/merge/despliegue, sin efectos externos.

---

## Resumen ejecutivo

Se investigaron y compararon 7 plataformas de compute gratuito. **GitHub Actions (público)** es el único con compute ilimitado y sin GPU. **Kaggle** ofrece el mayor volumen de GPU predecible (~30 h/semana, T4 x2) pero requiere verificación telefónica y tiene sesiones de 12 h. **GitHub Codespaces** da 120 core-hours/mes sin GPU. **Google Colab** tiene T4 gratuito pero límites no publicados y puede cortar sin aviso. **Hugging Face ZeroGPU** da solo 5 min/día. **Cloudflare Workers** da 100k requests/día con solo 10 ms CPU por request.

**Veredicto:** GitHub Actions en repositorio público es el candidato más robusto para ejecución real verificable sin costo. Kaggle es el mejor para cargas de GPU limitada. Ninguna plataforma gratuita ofrece GPU ilimitada ni workers persistentes sin intervención humana.

---

## K1-equivalente: Inventario de plataformas investigadas

| # | Plataforma | Tipo | GPU | Compute gratis | Límites clave | Fuente |
|---|-----------|------|-----|----------------|---------------|--------|
| 1 | GitHub Actions (público) | CI/CD | No | Ilimitado (estándar) | 6 h/trabajo, 35 d/flujo, 20 concurrentes | docs.github.com |
| 2 | GitHub Actions (privado) | CI/CD | No | $12/mes (~2000 min Linux) | Se agota, luego se paga o se bloquea | docs.github.com |
| 3 | GitHub Codespaces | Dev env | No | 120 core-hours/mes | 12 h/sesión, 15 GB storage | docs.github.com |
| 4 | Kaggle Notebooks | Notebook | Sí (T4 x2) | ~30 h/semana | 12 h/sesión, verif. teléfono, internet toggle | kaggle.com/docs |
| 5 | Google Colab | Notebook | Sí (T4, dinámico) | No publicado, muy limitado | 12 h/sesión, puede cortar sin aviso | research.google.com/colaboratory/faq |
| 6 | Hugging Face Spaces (ZeroGPU) | Spaces | Sí (RTX Pro 6000, compartido) | 5 min/día | 2 Spaces max, 50 GB efímero, se duerme | huggingface.co/docs |
| 7 | Cloudflare Workers | Serverless | No | 100k requests/día, 10 ms CPU/request | Sin estado persistente, 128 MB RAM | developers.cloudflare.com |

---

## K2-equivalente: Evaluación detallada por plataforma

### 1. GitHub Actions (repositorio público)

**Capacidad confirmada:**
- Compute estándar ilimitado y gratuito en repositorios públicos
- 2-core Linux runner, 8 GB RAM (público tiene más RAM que privado)
- 6 horas máximo por trabajo, 35 días máximo por flujo de trabajo
- 20 trabajos concurrentes, 5 en macOS
- Almacenamiento de artefactos: 500 MB (compartido con Packages)
- Caché: 10 GB por repositorio
- Acceso a Internet: Sí
- Autenticación: Cuenta de GitHub (gratuita)
- Artefactos y receipts: Sí, subir artefactos como salida del workflow

**Limitaciones:**
- Sin GPU en runners estándar
- Los runners más grandes son de pago incluso en público
- Máximo 6 horas por trabajo (requiere checkpointing para tareas largas)
- No hay persistencia entre workflows (salvo artefactos y caché)
- Requiere repositorio en GitHub (push autorizado por separado)

**Evidencia previa:** En este proyecto se ejecutó con éxito un render en GitHub Actions (run 41070373494, 5h0m44s, 2 cores sin GPU, produjo film.mp4 verificado con ffprobe: h264 1920x1080@30fps, audio AAC, 45.013s, 2.59MB).

### 2. GitHub Actions (repositorio privado)

**Capacidad confirmada:**
- $12 de compute incluido al mes (GitHub Free), equivalente a ~2000 minutos Linux 2-core
- Se reinicia al inicio de cada ciclo de facturación

**Limitaciones:**
- Se agota el presupuesto; después se paga o se bloquea
- Mismas limitaciones técnicas que el público (sin GPU, 6 h/trabajo)

### 3. GitHub Codespaces

**Capacidad confirmada:**
- 120 core-hours al mes (cuenta personal gratuita)
- 15 GB de almacenamiento mensual
- Máquina 2-core = 60 horas al mes; 4-core = 30 horas; 8-core = 15 horas
- 12 horas máximo por sesión, 30 minutos de inactividad por defecto
- Los códigos espaciados se retienen 30 días antes de eliminación

**Limitaciones:**
- Sin GPU en ninguna máquina
- El almacenamiento se cobra incluso cuando el codespace está detenido
- No se puede auto-alojar
- Las organizaciones no tienen cuota gratuita

### 4. Kaggle Notebooks

**Capacidad confirmada:**
- ~30 horas de GPU por semana (cuota flotante, puede ser más en semanas de baja demanda)
- 20 horas de TPU por semana (separado)
- GPU T4 x2 (dos tarjetas Tesla T4, 16 GB cada una), 4 CPU cores, 29 GB RAM
- 12 horas máximo por sesión (CPU y GPU), 9 horas en TPU
- 20 GB de disco persistente en /kaggle/working durante la sesión
- Cuota se reinicia los sábados a las 00:00 UTC
- Internet: toggle en opciones de sesión (activado por defecto en notebooks nuevos)
- CLI oficial para push, run y pull de notebooks desde terminal

**Limitaciones:**
- Requiere verificación de teléfono para GPU y acceso a Internet
- Las sesiones interactivas se detienen por inactividad (20-60 min)
- No hay persistencia fuera de /kaggle/working al terminar la sesión
- Máximo 2 sesiones GPU en paralelo (reportado por la comunidad)
- La cuenta de este proyecto ya tiene verificación telefónica y token OAuth configurado (según bitácora previa)

**Evidencia previa:** Este proyecto ya ejecutó renders en Kaggle con éxito (run 5, ~7.5h, GPU T4 x2 vía swangle, film.mp4 verificado).

### 5. Google Colab

**Capacidad confirmada:**
- GPU T4 gratuita cuando disponible (no garantizada)
- Sesiones de máximo 12 horas
- CPU runtimes siguen funcionando cuando se agota la cuota de GPU

**Limitaciones:**
- Google NO publica límites de GPU ni cuotas (dinámicas, varían con la demanda)
- Puede cortar el acceso a GPU sin aviso ("You cannot currently connect to a GPU due to usage limits")
- Los usuarios reportan esperas de 1 a 5 días para recuperar acceso a GPU
- No hay persistencia garantizada; los archivos en disco se borran al terminar la sesión
- Prioriza usuarios que están programando activamente en el notebook

### 6. Hugging Face Spaces (ZeroGPU)

**Capacidad confirmada:**
- Static Spaces: ilimitados y gratuitos para todos
- ZeroGPU Gradio Spaces: hasta 2 Spaces en cuentas personales gratuitas (en buen estado: email verificado, cuenta >30 días)
- ZeroGPU: NVIDIA RTX Pro 6000 Blackwell (48 GB versión large, 96 GB versión xlarge)
- Cuota diaria: 5 minutos de GPU para cuentas gratuitas, 2 min no autenticados, 40 min PRO
- La cuota se reinicia 24 horas después del primer uso de GPU (no a medianoche)
- 50 GB de disco efímero (se pierde al reiniciar o detener)

**Limitaciones:**
- 5 minutos al día es insuficiente para renderizado real
- Solo compatible con Gradio SDK
- Los Spaces gratuitos se duermen tras inactividad
- Crear Gradio o Docker Spaces en compute ahora requiere plan de pago (PRO desde $9/mes)

### 7. Cloudflare Workers

**Capacidad confirmada:**
- 100,000 requests por día (reset a las 00:00 UTC)
- 10 ms de CPU por request
- 128 MB de memoria por isolate
- 100 Workers por cuenta, 5 Cron Triggers
- 50 subrequests por request
- 64 MiB de tamaño de Worker

**Limitaciones:**
- 10 ms de CPU es insuficiente para casi cualquier tarea de renderizado o cómputo real
- Sin estado persistente entre requests
- Sin GPU
- Error 1027 al exceder el límite diario (no se cobra, solo se detiene)

---

## K3-equivalente: Separación de capacidades confirmadas vs. inferidas

| Capacidad | GitHub Actions (público) | Kaggle | Colab | Codespaces | HF ZeroGPU | CF Workers |
|-----------|-------------------------|--------|-------|------------|------------|------------|
| Compute ilimitado | ✅ Confirmado | ❌ (30 h/sem) | ❌ (no publicado) | ❌ (120 core-h/mes) | ❌ (5 min/día) | ❌ (100k req/día) |
| GPU | ❌ | ✅ Confirmado (T4 x2) | ✅ Confirmado (T4 dinámico) | ❌ | ✅ Confirmado (RTX Pro 6000 compartido) | ❌ |
| CUOTA PUBLICADA | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ |
| SESIÓN MÁXIMA | 6 h | 12 h | 12 h | 12 h | N/A (request-based) | 10 ms/request |
| PERSISTENCIA | Artefactos 500 MB | /kaggle/working 20 GB | No (se borra) | 15 GB (cobrado aunque detenido) | 50 GB efímero | No |
| INTERNET | ✅ | ✅ (toggle) | ✅ | ✅ | Limitado (puertos 80/443/8080) | ✅ |
| VERIF. TELÉFONO | ❌ | ✅ Requerida | ❌ | ❌ | ❌ | ❌ |
| CLI DE PUSH | ❌ | ✅ (kaggle CLI) | ❌ | ❌ | ❌ | ❌ |
| COSTO REAL | $0 | $0 | $0 | $0 (dentro de cuota) | $0 (dentro de cuota) | $0 |

---

## K4-equivalente: Diseño de arquitectura modular

```
┌─────────────────────────────────────────────────────────────┐
│                    CHATGPT (planificador)                   │
│  - Planificación, priorización, auditoría de misiones        │
│  - Decide qué worker usar según la misión                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   OPENCODE (ejecutor local)                 │
│  - Coordina operativamente                                  │
│  - Lee/escribe estado, ejecuta comandos, comitea            │
│  - Se comunica con workers vía adapter                      │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  WORKER       │   │  WORKER       │   │  WORKER       │
│  ADAPTER      │   │  ADAPTER      │   │  ADAPTER      │
│  (GitHub      │   │  (Kaggle      │   │  (Colab       │
│   Actions)    │   │   CLI)        │   │   API)        │
└───────────────┘   └───────────────┘   └───────────────┘
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  WORKER       │   │  WORKER       │   │  WORKER       │
│  RUNTIME      │   │  RUNTIME      │   │  RUNTIME      │
│  (Actions     │   │  (Kaggle      │   │  (Colab       │
│   runner)     │   │   notebook)   │   │   notebook)   │
└───────────────┘   └───────────────┘   └───────────────┘
```

### Componentes

| Componente | Responsabilidad |
|------------|-----------------|
| **ChatGPT** | Planificación, priorización, auditoría. Decide misión y worker. |
| **OpenCode** | Ejecutor local y coordinador operativo. Lee/escribe estado, ejecuta comandos. |
| **Worker adapter** | Interfaz uniforme de ejecución. Traduce misión a formato del worker específico. |
| **Worker runtime** | Compute local o remoto donde se ejecuta la misión. |
| **Mission** | Unidad de trabajo definida (input, output esperado, evidencia, receipt). |
| **Receipt** | Registro verificable de ejecución (hash SHA-256, timestamp, verdict, hallazgos). |
| **Evidence** | Artefactos, pruebas y logs de la ejecución. |
| **Registry** | Descubrimiento, estado y capacidades de workers disponibles. |
| **Recovery** | Recuperación segura ante fallos (checkpointing, rollback, reintento). |
| **GitHub** | Persistencia documental y evidencia (cuando esté autorizado). |

### Propiedad de cambio de worker

La arquitectura permite cambiar de worker sin rediseñar todo el sistema: cada worker adapter implementa la misma interfaz (enviar misión, consultar estado, descargar resultado, generar receipt). OpenCode solo necesita conocer el adapter activo.

---

## K5-equivalente: Evaluación de la arquitectura propuesta

### ¿Es necesario el bridge de ChatGPT?

**No.** Para la arquitectura de workers, el bridge no aporta valor. Los workers se comunican vía APIs o CLI oficiales (GitHub Actions API, Kaggle CLI), no vía automatización de navegador.

### Alternativa más segura y robusta

Para el objetivo actual (renders de video, verificación de receipts), la mejor opción gratuita es:

1. **GitHub Actions (público)** para CPU — ilimitado, sin GPU, ya probado exitosamente en este proyecto.
2. **Kaggle** para GPU — ~30 h/semana, ya probado exitosamente en este proyecto.
3. **Colab** como fallback — solo si Kaggle y Actions fallan, dado que sus límites no están publicados.

### Arquitectura recomendada (sin bridge)

```
Usuario → OpenCode (modelo gratuito cloud o local) → 
  → GitHub Actions (CPU, ilimitado) O Kaggle (GPU, 30 h/semana) →
  → Artefacto + Receipt (SHA-256, ffprobe verificación) →
  → Commit local (cuando autorizado) → BITACORA_VIVA.md
```

---

## K6-equivalente: Propuesta de piloto (descartable, sin ejecutar)

### Diseño del piloto

| Elemento | Especificación |
|----------|----------------|
| **Directorio** | `C:\Users\Usuario\AppData\Local\Temp\opencode\pilot-workers-2026-11-27\` (aislado, temporal) |
| **Proyecto sintético** | Carpeta con 3 archivos `.txt` y un script Python trivial que calcula hashes |
| **Credenciales** | Ninguna. No se usa API key, no se hace login en plataformas durante el diseño. |
| **Repositorios reales** | Ninguno. No se clona, no se hace push, no se accede a GitHub. |
| **Push** | Prohibido explícitamente. |
| **Producción** | No hay despliegue. |
| **Servicios persistentes** | No se instala ningún servicio. |
| **Instalación** | No se instala nada hasta decisión posterior. |

### Ciclo a probar (en diseño)

1. **Planificación:** Crear `mission.json` con 1 misión sintética (ej. "generar archivo de prueba y verificar hash").
2. **Ejecución:** Simular envío a worker (GitHub Actions workflow o Kaggle notebook) con input definido.
3. **Verificación:** Comprobar que el artefacto de salida existe y tiene el hash SHA-256 esperado.
4. **Receipt:** Generar `receipt.json` con hash SHA-256 del artefacto, timestamp, worker usado, veredicto (PASS/FAIL).
5. **Iteración:** Si falla, repetir con corrección; si pasa, marcar misión como completada.
6. **Terminación:** Cuando la misión pasa o se agotan los intentos, detener y generar informe final.

### Criterios de aceptación

- El artefacto sintético se crea con el contenido esperado.
- El receipt se genera con hash SHA-256 verificable.
- El proceso termina por sí solo (no loop infinito).
- No se modifican archivos fuera del directorio piloto.
- No hay efectos de red ni credenciales expuestas.

### Criterios de rechazo

- Cualquier intento de acceso a credenciales reales.
- Cualquier operación de push a repositorio remoto.
- Cualquier modificación del checkout principal.
- Cualquier cargo o requisito de tarjeta de crédito.

---

## Ranking final de candidatos

| Puesto | Plataforma | Score | Justificación |
|--------|-----------|-------|---------------|
| 1 | GitHub Actions (público) | 9/10 | Compute ilimitado, sin GPU, ya probado, artefactos verificables, 6 h/trabajo |
| 2 | Kaggle | 8/10 | GPU real (T4 x2), ~30 h/semana publicado, ya probado, pero requiere verif. teléfono |
| 3 | GitHub Codespaces | 6/10 | 120 core-hours/mes, sin GPU, 12 h/sesión, storage cobrado aunque detenido |
| 4 | Google Colab | 4/10 | GPU T4 pero límites no publicados, puede cortar sin aviso |
| 5 | Hugging Face ZeroGPU | 2/10 | Solo 5 min/día, insuficiente para renderizado real |
| 6 | Cloudflare Workers | 1/10 | 10 ms CPU/request, insuficiente para cómputo real |

---

## Veredicto y siguiente paso

### Veredicto: **GITHUB ACTIONS (PÚBLICO) + KAGGLE (GPU)** como workers principales

Esta combinación ya tiene evidencia de éxito en este proyecto:
- GitHub Actions produjo film.mp4 verificado (run 41070373494)
- Kaggle produjo film.mp4 verificado (run 5, ~7.5h)

### Siguiente paso (cuando se autorice)

Diseñar y ejecutar el piloto descartable en directorio temporal, usando GitHub Actions como worker principal y Kaggle como worker de GPU secundario, generando receipts verificables con SHA-256 para cada ejecución.

---

*Fin de la Fase L. Detenido según autorización: investigación y documentación únicamente.*
