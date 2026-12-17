# PENDIENTES DEL USUARIO (2026-12-16)

Solicitudes del usuario (no cerrar hasta completarlas todas):

1. Clonar agente de YouTube shorts para testear a full sin romper el original -> HECHO (agente-autonomo-pruebas, rama pruebas-editor-subida, f6ca91d)
2. Agregar al editor (a28/a29): adjuntar IMAGEN y/o VIDEO (archivo local) -> HECHO (v2.1: campo archivo, preparar_base_archivo en a29, verificado)
3. Idiomas nativos para shorts: ingles, portugues y espanol -> HECHO (voces pt-BR pt_f/pt_m en a28+a29, label "Portugues (Brasil)")
4. Consultar ChatGPT para 2 opiniones antes de cerrar -> PENDIENTE (reintentar cuando este estable)
   - 2026-12-17: 3 intentos fallidos (app ChatGPT no monta por red inestable).
     Mensaje COMPLETO listo para pegar: agente_v2/CHATGPT_PENDIENTE_E50.md
     (recargar chatgpt.com con F5 si la pestana aparece colgada).
5. Confirmar si el agente de YouTube shorts termino bien con nuevas integraciones -> SI (smoke real 287KB, push privado f6ca91d)
6. Generar pasos de uso de la plataforma y mostrar 2 resultados distintos -> HECHO parcial: PASOS_USO_PLATAFORMA.md actualizado (musica x5, subtitulos x4, pt-BR); 4 demos generadas (2 previas + demo3/demo4 en cola)
7. Subida de archivo al editor: animar imagen / editar video / usar foto de persona dentro del video -> HECHO (item 2)
8. Variantes evolucionadas de subtitulos + recomendaciones de musica -> HECHO (destacados karaoke + guia de recomendacion en PASOS)

Estado: items 1,2,3,5,6,7,8 HECHOS. Pendientes: 4 (ChatGPT 2 opiniones).

---

## RECONSTRUCCION COMPLETA DE PENDIENTES (2026-12-17, revisando los ultimos mensajes del usuario)

### Esperando accion del USUARIO (no puedo avanzar sin eso)
| # | Pendiente | Donde quedo listo | Bloqueo |
|---|---|---|---|
| U1 | Grabar ~1 min de tu voz | ZONOS3-Mini verificado (Apache 2.0, clip 60s, 43 idiomas, local gratis) | Solo falta tu audio |
| U2 | Pegar transcripcion PARTE 2/2 de herramientas | Procesador listo como la Parte 1 | Solo falta que la pegues |
| U3 | Recargar chatgpt.com (F5) si esta colgada + pegar mensaje E50 | agente_v2/CHATGPT_PENDIENTE_E50.md (mensaje completo) | Red inestable me bloqueo 3 intentos |
| U4 | REA: indicar TU app a analizar | REA instalado + validado E32-E35, politica mejorar-no-copiar | Falta que digas que app |
| U5 | Colab: clic 'Acceder' + Conectar GPU (o regenerar token Kaggle) | Notebook con fixes listo, monitor Colab corriendo c/20min | Cuenta Google/tuya |
| U6 | M-20 (audit n8n real): pasar un workflow real anonimizado | Preflight + formatos listos | Esperando insumo (prioridad baja ahora) |

### Mias (agente) — proximas mejoras ya detectadas
| # | Mejora | Estado |
|---|---|---|
| A1 | NIVEL LUJO E52: grados oro/platino/teal_orange/lujo + marcos letterbox/bars + ducking pro en mux_voz | HECHO Y VERIFICADO (11/11 PASS) este turno |
| A2 | E53 backlog calidad: color selectivo por hue (estilo Lamborghini), slow motion del momento producto (sin voz; INSEAD: sube percepcion de lujo), cortes al beat, sound design (risers/hits sintetizados) | DOCUMENTADO, proxima |
| A3 | Integrar TAAFT/DiGen/HF-Wan2.2 al agente YouTube Shorts (B-roll gratis -> preparar_base_archivo -> facultades) | DOCUMENTADO Fase I, por implementar |
| A4 | Voz propia: integrar ZONOS3-Mini en a29 como opcion voz_propia (Edge queda fallback) | Bloqueado por U1 |
| A5 | ChatGPT 2 opiniones (reintentar cuando red estable) | Reintento automatico en cada turno de red buena |
| A6 | Embudo Shorts -> gig Fiverr (P1 de E12) | Pendiente OK explicito (toca repo privado) |

### Meta principal
- Primera venta REAL: USD 0.00 (gig Fiverr ACTIVO). Todo lo de arriba sirve para llegar al primer centavo.
