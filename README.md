# Recover Studio 0.1 — Windows

Interfaz en español para recuperación **desde imágenes de disco** usando PhotoRec, herramienta libre de CGSecurity. La aplicación funciona sin Internet y no requiere servicios de pago.

## Estado y limitaciones

- **Implementado:** detección de discos Windows (PowerShell Get-Disk), selección de imágenes `.img/.dd/.raw/.bin/.001/.iso`, tipos de archivo, inicio/cancelación de PhotoRec, enumeración de resultados y apertura en el Explorador.
- **Unidad física:** se delega al QPhotoRec oficial mediante el botón de modo avanzado; no hay integración automática con sectores físicos en esta versión.
- **No implementado:** recuperación de nombres/carpetas originales, clonación de discos dañados, predicción fiable de recuperabilidad, descifrado BitLocker, Android y escaneo propio de datos.
- **Progreso:** se indica en ejecución/finalizado, pero **no** porcentaje real (PhotoRec no suministra una API estable de progreso para esta integración).
- **Seguridad:** no trabaja escribiendo sobre la imagen original. El programa NO puede comprobar de forma infalible si el destino pertenece al mismo disco físico. Verifica esto antes de iniciar. Ejecutar la aplicación por sí misma desde un disco afectado puede sobrescribir datos borrados; utiliza otro equipo o medio de arranque cuando sea necesario.
- No todos los archivos recuperados son íntegros. PhotoRec normalmente no conserva el nombre ni la carpeta original.

## Uso inmediato (Windows 10/11)

1. Instala Python 3.12 o superior desde python.org, o usa el EXE compilado por GitHub Actions.
2. Descarga **TestDisk & PhotoRec** de https://www.cgsecurity.org/wiki/TestDisk_Download (versión estable preferentemente). Extrae el ZIP en otra unidad distinta de la afectada.
3. Abre Recover Studio (`python main.py`) y selecciona `photorec_win.exe` del paquete extraído.
4. Selecciona una imagen de disco **de tu propiedad o para la que tienes autorización**.
5. Selecciona una carpeta de salida en **otra unidad física** (nunca en el soporte afectado), elige tipos de archivo y acepta la advertencia.
6. Inicia el proceso. PhotoRec crea subcarpetas `recup_dir.1`, etc. Haz clic en `Ver resultados` al finalizar.

**Importante:** para crear una imagen forense o recuperar de un disco físicamente dañado, utiliza primero herramientas adecuadas fuera de esta MVP, idealmente desde otro ordenador y con un procedimiento de sólo lectura. Si el disco hace ruidos extraños o desaparece, detén las pruebas y evalúa recuperación profesional.

### Unidades físicas

Para recuperar de una unidad física directamente, selecciona el motor PhotoRec y pulsa **Abrir PhotoRec (modo avanzado)**. Esto ejecuta `qphotorec_win.exe` del mismo directorio (cuando existe), que es una aplicación independiente. Sigue su documentación oficial y elige un destino en otra unidad. Puede requerir permisos de administrador.

## Compilar en GitHub Actions

1. Crea un repositorio GitHub y sube los archivos de este ZIP, **incluyendo `.github/workflows/build-windows.yml`**. La carpeta `.github` puede estar oculta en algunos exploradores.
2. Abre `Actions` y selecciona `Compilar Recover Studio Windows` → `Run workflow`. También se ejecuta al subir cambios a `main`.
3. Descarga el artefacto `RecoverStudio-Windows` con `RecoverStudio.exe`. Por motivos de licencia, procedencia y seguridad, el EXE **no incluye** PhotoRec. Debes descargarlo separadamente desde CGSecurity.
4. Por defecto los ejecutables de GitHub Actions no están firmados; Windows SmartScreen puede advertirlo. Verifica su procedencia y considera firmar versiones de distribución.

## Arquitectura modular propuesta

```text
recover_studio/
  app.py       interfaz Windows (MVP Tkinter)
  core.py      validaciones + adaptador CLI PhotoRec + gestión de procesos
  devices.py   diagnóstico de discos (Windows)
tests/         pruebas de regresión
.github/       compilación automatizada para Windows
```

**Fase siguiente:** aislar los contratos `DeviceProvider`, `RecoveryEngine`, `JobScheduler` y `RecoveryCatalog` y crear adaptadores Windows (PowerShell / Win32), PhotoRec, TestDisk y Sleuth Kit. UI futura Flutter, compartiendo el diseño, no el código de Tkinter. Android: cliente Flutter/Kotlin con USB Host para medios OTG compatibles y recuperación de fuentes accesibles (sin prometer acceso a datos borrados internos bajo cifrado).

## Licencia

El código propio del prototipo se distribuye bajo MIT. PhotoRec y TestDisk son programas independientes con licencia GPL; al redistribuirlos o integrarlos más estrechamente, deben cumplirse sus licencias, avisos y disponibilidad de código fuente. La aplicación no descarga ni ejecuta binarios arbitrarios de Internet.
