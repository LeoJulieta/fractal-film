# Sprint Primer Cliente — De demostración técnica a servicio vendible

> Basado en recomendación de ChatGPT (Informe de continuidad, 18-dic-2026)
> Objetivo: Conseguir el PRIMER INGRESO REAL (USD > 0) transformando la capacidad técnica en servicio vendible.
> Costo USD 0. Sin n8n instalado. Sin APIs pagas.

---

## 1. Diagnóstico: Por qué aún no hay ventas

| Problema | Estado | Impacto |
|----------|--------|---------|
| Capacidad técnica excelente (E53, 90/100 QC) | ✅ Listo | Alto — pero sin monetizar |
| Gig Fiverr activo (auditoría n8n) | ✅ Publicado | Medio — sin ventas aún |
| Primer ingreso real | ❌ USD 0.00 | Crítico — es el objetivo del proyecto |
| YouTube Shorts: 8×/día, sin embudo a Fiverr | ⚠️ Operativo | Medio — no convierte |

**Diagnóstico de ChatGPT**: "La tecnología ya no es el principal cuello de botella." El problema no es la calidad del video, es la **demanda comercial** y el **circuito de ingresos**.

---

## 2. Estrategia: Fiverr Primero (no YouTube)

ChatGPT recomienda priorizar Fiverr sobre YouTube Shorts para el primer ingreso porque:

| Criterio | Fiverr | YouTube Shorts |
|----------|--------|----------------|
| Tiempo al primer ingreso | Días/semanas | Meses |
| Demanda comercial demostrada | ✅ Gigs con 476 y 195 reseñas en auditoría n8n | ❌ Difícil de validar |
| Embudo directo a pago | ✅ Cliente paga por servicio | ❌ Requiere audiencia + monetización |
| Control del precio | ✅ Tú fijas USD 10/35/75 | ❌ AdSense/YPP lejano |
| Prueba social | ✅ Reseñas verificables | ❌ Vistas ≠ ingresos |

**Decisión**: Mantener Fiverr como prioridad comercial #1. YouTube Shorts es complementario (embudo de tráfico), no la vía principal al primer dólar.

---

## 3. Sprint: 4 semanas al primer ingreso

### Semana 1: Optimizar el gig Fiverr

**Acciones:**
- [ ] Verificar que el gig esté publicado y visible en búsqueda
- [ ] Añadir palabras clave: "n8n audit", "workflow automation", "n8n debugger", "workflow error fixing"
- [ ] Crear 3 paquetes claros: Basic USD 10 / Standard USD 35 / Premium USD 75
- [ ] Añadir imágenes de galería: capturas de informes de auditoría (reales, con datos anonimizados)
- [ ] Añadir preguntas de requerimiento: "Adjunta el JSON exportado de tu workflow n8n", "¿Qué error o comportamiento inesperado ves?"
- [ ] Responder TODOS los mensajes en menos de 24h (mejora ranking de Fiverr)

**Entregable:** Gig Fiverr optimizado y listo para recibir órdenes

### Semana 2: Embudo YouTube → Fiverr

**Acciones:**
- [ ] Añadir CTA en descripción de Shorts: "¿Tu workflow n8n tiene errores? Audito tu JSON por USD 10. Link en biografía"
- [ ] Crear Short educativo: "3 errores comunes en n8n y cómo corregirlos" (usa el agente de Shorts con motor E53)
- [ ] Publicar 3-5 Shorts esta semana con el CTA
- [ ] Responder comentarios dirigiendo a Fiverr

**Entregable:** Shorts con CTA a Fiverr publicados

### Semana 3: Probar conversión con contacto directo

**Acciones:**
- [ ] Identificar usuarios de n8n en Reddit r/n8n, r/automation, foros
- [ ] Ofrecer auditoría gratuita de un nodo a cambio de reseña honesta
- [ ] Documentar 3 casos de éxito con antes/después
- [ ] Añadir esos casos como ejemplos en el gig Fiverr

**Entregable:** 3 casos de éxito documentados + primera reseña

### Semana 4: Cerrar primera venta

**Acciones:**
- [ ] Seguir respondiendo mensajes de Fiverr rápidamente
- [ ] Ajustar precios si hay demanda pero sin conversión (probar USD 8/25/50)
- [ ] Si llega un pedido, entregar en menos de 48h para obtener reseña 5★
- [ ] Documentar el circuito completo: Cliente → Pago → Entrega → Reseña

**Entregable:** PRIMER INGRESO REAL (USD > 0)

---

## 4. Métricas de éxito

| Métrica | Semana 1 | Semana 2 | Semana 3 | Semana 4 |
|---------|----------|----------|----------|----------|
| Vistas del gig | - | +20% | +50% | +100% |
| Mensajes recibidos | 0 | 1-3 | 3-5 | 5+ |
| Pedidos recibidos | 0 | 0 | 0-1 | **1+** |
| Ingreso real | USD 0 | USD 0 | USD 0 | **USD > 0** |

---

## 5. Reglas de oro (no negociables)

- **Costo USD 0** en todo el sprint
- **Sin n8n instalado** — auditoría es estática sobre JSON exportado
- **Sin prometer lo que no se entrega** — el gig dice "análisis estático, no acceso a tu cuenta"
- **Responder en menos de 24h** a mensajes de Fiverr
- **Entregar antes del plazo** prometido
- **Solicitar reseña** después de cada entrega exitosa
- **No clonar voces de anunciantes reconocidos** — usar voz propia del usuario (ZONOS3-Mini, clip 60s, Apache 2.0)

---

## 6. Archivos y commits de referencia

| Archivo | Importancia |
|---------|-------------|
| `agente_v2/OFERTA_FIVERR.md` | Copy del gig (paquetes, precios, descripción) |
| `agente_v2/PERFIL_FIVERR.md` | Perfil del vendedor (Leo Asili) |
| `agente_v2/tools/a06_analizador_n8n.py` | Motor de auditoría (baseline congelado SHA 019e467e) |
| `agente_v2/tools/a07_analizador_expresiones_code.py` | Analizador de expresiones Code (baseline SHA 834fc522) |
| `agente_v2/tools/a29_motor_render.py` | Motor de render compartido (para videos del embudo) |
| `agente_v2/tools/a38_orquestador_shorts.py` | Orquestador de Shorts (para embudo YouTube → Fiverr) |
| `fractal-film/BITACORA_VIVA.md` | Bitácora perpetua (registrar todo aquí) |

---

## 7. Próximo paso inmediato

**Esta semana:** Optimizar el gig Fiverr existente y crear el primer Short con CTA a Fiverr. El objetivo es tener al menos 1 mensaje de cliente interesado antes del domingo.

**No hacer:** No gastar tiempo mejorando la calidad técnica del video (ya está en 90/100 EXCELENTE). El cuello de botella es comercial, no técnico.

---

> "La tecnología ya no es el principal cuello de botella." — ChatGPT, Informe de continuidad, 18-dic-2026
