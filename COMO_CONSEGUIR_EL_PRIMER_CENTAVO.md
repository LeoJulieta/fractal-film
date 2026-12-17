# CÓMO CONSEGUIR EL PRIMER CENTAVO — Plan verificado (2026-12-01)
> Todo costo $0. Datos con fuente. El asistente construyó y verificó lo que
> está listo; **tú ejecutas lo que requiere TU cuenta/correo** (no tengo
> permiso para crear cuentas ni enviar mensajes desde las tuyas).

---

## RUTA A — Clickworker (primer pago más rápido, sin crear producto)
**Por qué:** tareas desde $0.02, retiro €5 vía PayPal, sin espera de aprobación.

1. Regístrate en clickworker.com (tú, con tu correo).
2. Completa los tests de calificación (15-20 min).
3. Entra varias veces al día a tomar tareas → `task_scheduler.py --siguiente`
   te respeta el límite de 20 min entre tareas (anti-bots).
4. Registra cada ganancia: `python scripts/profit_tracker.py`.
5. Retiras a PayPal en cuanto llegues a €5.

**Realista:** 1-3 horas/día → primeros €5 en 3-7 días.

---

## RUTA B — Fiverr gig de IA/automatización (mejor ratio verificado)
**Por qué (datos 2026):** búsquedas Claude Code **+938%**, n8n **+125%**
(Fiverr Business Trends Index); competencia con **mediana 1-2 reviews**
(GigScope oct-2026). Es el único trío con crecimiento de 3 dígitos +
competencia baja.

1. Abre `out/gigs_fiverr_generados.json` → gig **`agente_ia`** ya generado:
   - Título: *Agente de IA y Automatización (n8n / Custom GPT)*
   - Paquetes: $10 / $35 / $75 · Entrega 3 días
2. Publícalo en Fiverr (cuenta tuya): Copia título/descripción/paquetes.
3. Imagen del gig: usa uno de los mockups PNG (`out/mockups/*.png`) o Canva gratis.
4. **Antes del primer pedido:** haz 1 Custom GPT de ejemplo en
   chat.openai.com (gratis) para tener portafolio real.
5. Respondes TÚ los mensajes (máx. 1 pedido al inicio para no quemarte).

**Realista:** 1-3 semanas al primer pedido ($10).

---

## RUTA C — Comercios locales sin web (demo-first, tu ciudad)
**Por qué (datos 2026):** respuesta fría 5-15%, cierre 20-30%
→ ~30-50 pitches = 1 cliente. Precio de mercado: **$500-2,500** por web
+ $50-150/mes de mantenimiento (Gonovu/Clutch 2026).

**Pipeline YA construido y verificado (1 comando):**
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\iniciar-primer-centavo.ps1 -Ciudad "Madrid" -Tipo "peluqueria"
```
Eso genera:
- `out/prospeccion/*.json` — comercios SIN web y CON teléfono (OSM, gratis, legal ODbL)
- `out/mockups/*.html + *.png` — landing personalizada **ya hecha** (demo-first: el mockup ES la venta)
- `out/contacto_frio/lote_*/ *.md` — 3 mensajes por comercio (Día 0 / Día 3 / Día 8)

**Tú ejecutas (ritmo humano, anti-antibot):**
1. Mándas **máx. 15/día**, pausa 90-300 s entre envíos, desde TU correo/WhatsApp.
2. Adjunta el PNG del mockup. Los mensajes ya dicen "ya le hice el mockup".
3. Si responden → les pasas el HTML y cobras **$500-1,000** por la web
   (precios documentados) o el plan **$79-149/mes** sin upfront (WaaS).

---

## Estado del pipeline (verificado hoy)
| Componente | Estado |
|---|---|
| Escáner OSM con teléfono (`escaner_comercios.py`) | ✅ Madrid peluquería/cafetería/pizzería probados |
| Mockups HTML+PNG (`generador_mockup.py --png`) | ✅ 15+15 generados, PNG visual verificado |
| Contactos ritmo humano (`generador_contacto_frio.py`) | ✅ límite 15/día, pausas 90-300 s, 3 toques |
| Lanzador 1 comando (`iniciar-primer-centavo.ps1`) | ✅ end-to-end verificado |
| Gig Fiverr `agente_ia` | ✅ generado en `out/gigs_fiverr_generados.json` |
| Kaggle LLM (nube gratis, qwen3:32b) | ⏳ push #3 corriendo con triple-fix |
| Profit tracker | ✅ (recuerda: $575 son DEMO, real = $0.00) |

## Reglas recordadas
- **1 tarea / 20 min por plataforma** (task_scheduler.py).
- **Nada de cuentas nuevas a mi nombre**: tú te registras, yo preparo todo.
- Ganancia real solo cuando **tú confirmes** el pago recibido → bitácora.
