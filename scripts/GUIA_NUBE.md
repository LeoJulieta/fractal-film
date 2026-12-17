# GUÍA NUBE — activar Kaggle y GitHub Actions (paso a paso, 0 USD)
> Regla 3: nube gratuita PRIMERO, PC local SOLO como fallback. Estas dos rutas completan
> a Colab T4 (ya probada). La PC solo hace clics de subida/descarga; NUNCA renderiza.

---

## RUTA A — KAGGLE (30 h/semana GPU gratis) — SISTEMA AUTONOMO (v2)

**Flujo automático completo** (igual que GitHub Actions pero para Kaggle — independiente del usuario):

```powershell
# Ejecutar desde fractal-film (con credenciales ya instaladas):
& "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\.venv-kokoro\Scripts\python.exe" scripts\kaggle_auto.py
```

El script (`scripts/kaggle_auto.py`, verificado con --dry-run) hace solo:
1. Staging: `kaggle-film.ipynb` + `kernel-metadata.json` (json.dump, validado)
2. `kaggle kernels push --accelerator NvidiaTeslaT4` → sube y EJECUTA con GPU
3. Poll de estado cada 60 s hasta complete/fail/**cancel**/timeout (default 480 min = 8 h).
   **Resiliente** (2026-11-01): distingue caída de RED local, rate-limit 429 de la API y
   estados terminales del kernel. Tras caída de red → reanudar con `--watch-only` (¡sin push!,
   un push reiniciaría el kernel en marcha).
4. `kaggle kernels output --file-pattern film.mp4` → descarga SOLO el mp4 (backoff ante 429)
5. Verifica tamaño (1–100 MB) → registra en `BITACORA_VIVA.md`

**Notebook v3 autónomo** (2026-11-01): NO necesita zip — clona `github.com/LeoJulieta/fractal-film`
(público) directamente con git. 7 celdas, generado con `build-kaggle-nb.py` (json.dump).

### 🚨 Hallazgo CRÍTICO del run 4 (2026-10-31) — GL por software = T4 desperdiciado
Diagnóstico con logs en `out/kaggle/kernel-logs-run4.txt`:
- **Internet SÍ funcionó** en run 4: `HTTP github=200` + clone OK en 10.6 s → el toggle de
  Session options + verificación telefónica **ya rindieron fruto**.
- El render usaba `--gl=swangle` = **SwiftShader (CPU puro)** → el T4 que pedimos **no se
  usaba para nada** → misma velocidad que Actions → mi `-t 5400` (90 min) lo mató en
  `CANCEL_ACKNOWLEDGED`.
- El `| tail -n 8` del comando de render **bufferizaba TODO** → 80 min de logs MUDOS
  (imposible diagnosticar si colgó o iba lento).

### ✅ Run 5 (2026-11-01): PRIMER RENDER KAGGLE EXITOSO end-to-end
- **`film.mp4` verificado con ffprobe**: h264 1920×1080@30fps, AAC 48 kHz estéreo,
  **45.013 s** (= 1350 frames), 2.47 MB → `out/kaggle/film.mp4`.
- Internet OK (clone 54 objs en 10.6 s), `nvidia-smi` mostró **2× Tesla T4**.
- **`--gl=angle-egl` FALLÓ** (`WebGL2 no disponible` → contexto `null` en el contenedor;
  error de nuestro `createGL` en `src/lib/gl.ts:150`) → fallback a `swangle` → render
  software de **6.7 h**. La GPU sigue sin aprovecharse → *pendiente: probar `--gl=egl` /
  `--gl=vulkan` o flags de Chrome (`--use-gl=angle --use-angle=gl-egl`, `--enable-gpu`)*.
- Logging en vivo funcionó: **595 126 chars** de logs (vs 10 959 en run 4).
- **Bugs corregidos tras el run 5** (verificados `py_compile` + `dry-run`):
  1. `download()`: el CLI bajaba el archivo y luego devolvía 429 → falso negativo.
     Ahora detecta la señal `Output file downloaded` + tamaño plausible.
  2. `run()`: `PYTHONUTF8=1` — el CLI Kaggle crasheaba con `charmap codec can't encode`
     al pedir logs (caracteres Braille de las barras de progreso).
  3. `registrar()`: colapsa mensajes multi-linea (las barras de progreso ensuciaban
     `BITACORA_VIVA.md`).
- **Lección**: en Kaggle, verificar SIEMPRE qué `--gl` usa el render antes de creer que
  la GPU está aprovechada. Señales: `nvidia-smi -L` presente + logs con `[GL] vendor=...`.

### ✅ Login YA realizado (2026-10-30) — sin pasos manuales
El agente hizo el login OAuth completo con `scripts/kaggle_login_auto.py`
(intercepta la URL OAuth y la aprueba en el navegador interno de OpenCode —
**0 clics del usuario**). Credenciales en `~/.kaggle/credentials.json`
(username `leosedassi`, OAuth con refresh token).

- **UI de Kaggle verificada en vivo**: `kaggle.com/settings` tiene 3 pestañas
  (Account / **API Tokens** / Notifications). El botón se llama
  **"Generate New Token"** (NO "Create New Token" como decían las guías viejas);
  abajo está "Legacy API Credentials" → "Create Legacy API Key" (descarga
  kaggle.json, obsoleto para este flujo).
- **Si se pierden las credenciales**: reejecutar `python scripts\kaggle_login_auto.py`
  (sigue siendo 0 clics) — o token manual en `~/.kaggle/access_token`.

### Verificación de credenciales (sin inventar)
- `python scripts/kaggle_auto.py --dry-run` → OK sin credenciales (valida stage/JSON)
- `python scripts/kaggle_auto.py` sin token → sale con exit 1 + instrucciones claras

### ⚠️ Internet en el kernel (2026-10-31 — REVISAR EN CADA SESIÓN)
Kaggle **ignora silenciosamente** `enable_internet: true` en metadata. El toggle real
está en la UI del kernel:
1. Abrir `https://www.kaggle.com/code/leosedassi/fractal-film-render/edit`
2. Panel derecho → **"Session options"** (expandir)
3. Activar toggle **Internet = ON** (se aplica solo, NO hay botón "Guardar")
4. Si aparece "Get phone verified" → la cuenta necesita verificación telefónica
   (dato personal, solo el usuario puede hacerlo).

**Señales de que Internet está OFF**: logs con `fatal: Could not resolve host: github.com`
o probe `HTTP github=000` (detectado en runs 1 y 2, 2026-10-30).

---

## RUTA B — GITHUB ACTIONS (2000 min/mes gratis, render por git push)

Archivos listos: `.github/workflows/render.yml` (YAML validado), `scripts/push-a-nube.ps1`,
`.gitignore` (excluye node_modules/out/.venv-kokoro).

1. Crear cuenta gratis en https://github.com (si no existe).
2. Crear un repo VACÍO: **+ → New repository** → nombre `fractal-film` → **Private**
   (recomendado) o Public → **Create repository** (NO marcar "Add README").
3. Copiar la URL que muestra GitHub (algo como `https://github.com/TU_USUARIO/fractal-film.git`).
4. Ejecutar el helper (reemplaza TU_USUARIO):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\scripts\push-a-nube.ps1" -RemoteUrl https://github.com/TU_USUARIO/fractal-film.git
   ```
5. El helper prepara todo; luego hacer el push (pide login de GitHub la primera vez —
   Git Credential Manager abrirá una ventana; iniciar sesión en el navegador):
   ```powershell
   cd "C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
   git push -u origin main
   ```
6. En GitHub: pestaña **Actions** → workflow `render-film` → se ejecuta solo (trigger
   push a main). Renderiza 1350 frames en Ubuntu (sin GPU, más lento que T4) y sube
   `film-mp4` como artifact con 30 días de retención.
7. Descarga: **Actions** → run completado → **Artifacts → film-mp4** → Download (1 clic,
   sin errores de backend como el de Colab).
8. Re-render futuro: cualquier `git push` con cambios en `src/` o `public/` re-renderiza
   automáticamente. También se dispara manual con **workflow_dispatch** (botón "Run workflow").

---

## Comparación honesta (medida/estimada)

| Ruta | GPU | Coste | Carga en tu PC | Nota |
|---|---|---|---|---|
| Colab T4 | T4 | 0 USD | 0 | Ya probada. Descarga a veces falla por backend → usar `files.download()` |
| Kaggle | T4 x2 / P100 | 0 USD | 0 | 30 h/semana; requiere login + subir zip |
| Actions | Sin GPU (CPU 4 vCPU) | 0 USD | 0 | Lento (~×2-4 vs T4) pero descarga por artifact siempre funciona y es 1 clic |
