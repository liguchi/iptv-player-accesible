# Radio Broadcaster Accesible 🎙️📻

**Radio Broadcaster Accesible** es una estación y mezclador de radio en vivo para Windows, desarrollada con **wxPython**, especialmente diseñada para ser **100% compatible y accesible con lectores de pantalla (NVDA, JAWS y Narrador de Windows)**.

Permite emitir simultáneamente música desde archivos locales y audio del micrófono en vivo, con **controles de volumen totalmente independientes**, **atenuación automática (Auto-Ducking)** y dos modos de transmisión: **Servidor Local Integrado** y **Servidor Icecast 2 / Shoutcast**.

---

## 🌟 Características Principales y Mejoras Implementadas

1. **Fuentes de Audio Independientes y Streaming Desacoplado**:
   - **Música local**: Reproductor con soporte para archivos `.mp3`, `.wav`, `.flac`, `.ogg`, `.aiff`, etc. Remuestreo dinámico de alta fidelidad para cualquier frecuencia de muestreo (22.05 kHz, 32 kHz, 44.1 kHz, 48 kHz, 96 kHz).
   - **Codificación MP3 desacoplada**: La mezcla de audio local y la compresión de red corren en hilos separados, eliminando por completo cualquier chasquido o corte (*dropout*) en los auriculares del locutor.
   - **Micrófono en vivo**: Captura con baja latencia mediante `sounddevice` con fallback automático al dispositivo predeterminado si se desconecta una interfaz USB.
   - **Volúmenes separados**:
     - Volumen de música (0% a 100%).
     - Volumen y ganancia de micrófono (0% a 150%).
     - Volumen de monitoreo local en auriculares (0% a 100%).

2. **Atenuación Automática de Música (Auto-Ducking)**:
   - Al abrir el micrófono (F6), la música disminuye su volumen automáticamente (por defecto al 25%) con una curva de transición suave sin chasquidos. Al silenciar el micrófono, la música vuelve fluidamente a su volumen original.

3. **Monitoreo Local en Auriculares y Prueba de Voz**:
   - El locutor escucha la música en sus auriculares o altavoces locales sin acoples ni eco.
   - En la ventana de configuración de tarjetas de sonido (`F3`), se incluye un botón para **probar el micrófono grabando 2 segundos de voz y reproduciéndolos al instante**, permitiendo comprobar retorno y ganancia antes de salir al aire.

4. **Dos Modos de Emisión (Broadcasting)**:
   - **Servidor Local Integrado**: Inicia un servidor HTTP continuo (`http://localhost:8000/en_vivo.mp3` o con tu IP local). Incluye detección de IP local incluso en redes aisladas sin acceso a internet exterior.
   - **Servidor Icecast 2 / Shoutcast**: Emite hacia cualquier servidor de radio en internet con protocolo `SOURCE` estándar, autenticación y metadatos de la emisora (título, género, bitrate configurable de 96 a 320 kbps).
   - **Supervisión de conexión**: Detecta caídas inesperadas de red en segundo plano y avisa al locutor mediante voz y alerta sonora.

5. **Accesibilidad Integral para Personas Ciegas y Baja Visión**:
   - **Voz directa con NVDA**: Utiliza `nvdaControllerClient64.dll` para emitir anuncios instantáneos hablados con llamadas seguras entre hilos (`wx.CallAfter`).
   - **Señales sonoras táctiles (Earcons)**:
     - *Micrófono abierto*: Tono ascendente nítido (D5 a A5).
     - *Micrófono silenciado*: Tono descendente (A5 a D5).
     - *Emisión iniciada*: Acorde musical ascendente C-E-G.
     - *Emisión detenida*: Acorde descendente G-C.
     - *Atenuación activada/desactivada*: Beep sonoro.
     - *Ajuste de volumen*: Clic sonoro breve de confirmación.
     - *Alerta o caída de conexión*: Tono grave de advertencia.
   - **Controles nativos**: Todos los controles disponen de nombres accesibles, textos de ayuda y compatibilidad MSAA / UI Automation.

---

## ⌨️ Atajos de Teclado Globales

Puedes operar la radio por completo desde cualquier parte del programa con el teclado:

| Atajo | Función |
| :--- | :--- |
| **F5** | **Transmitir / Detener Transmisión** (Alternar en el aire) |
| **F6** | **Abrir / Silenciar Micrófono** (Con señal sonora táctil) |
| **Ctrl + D** | **Activar / Desactivar Atenuación Automática (Ducking)** |
| **F7** | **Reproducir / Pausar Música** |
| **F8** | **Detener Música** |
| **F9** | **Pista Siguiente** |
| **F10** | **Pista Anterior** |
| **Ctrl + O** | **Añadir archivos de música** a la lista de reproducción |
| **Supr (Delete)** | **Eliminar pista seleccionada** de la lista (mantiene la sincronía) |
| **Enter / Espacio** | Reproducir pista seleccionada en la lista |
| **Ctrl + Flecha Arriba** | **Subir volumen de música (+5%)** con anuncio hablado |
| **Ctrl + Flecha Abajo** | **Bajar volumen de música (-5%)** con anuncio hablado |
| **Alt + Flecha Arriba** | **Subir volumen de micrófono (+5%)** con anuncio hablado |
| **Alt + Flecha Abajo** | **Bajar volumen de micrófono (-5%)** con anuncio hablado |
| **Shift + Flecha Arriba** | **Subir volumen de monitoreo (+5%)** con anuncio hablado |
| **Shift + Flecha Abajo** | **Bajar volumen de monitoreo (-5%)** con anuncio hablado |
| **F1** | **Abrir Guía Accesible de Ayuda y Atajos** |
| **F2** | **Configurar Servidor de Transmisión** (Local o Icecast) |
| **F3** | **Seleccionar Tarjetas de Sonido y Dispositivos de Audio** |
| **Alt + F4** | Salir del programa |

---

## 🚀 Requisitos e Instalación

El programa requiere **Python 3.10+** (probado y verificado en Python 3.15).

Las librerías necesarias son:
```bash
pip install -r requirements_radio.txt
```

*(Librerías principales: `wxPython`, `sounddevice`, `soundfile`, `lameenc`, `numpy`)*

---

## ▶️ Ejecución

Para iniciar el programa:
- Haz doble clic en el archivo **`ejecutar_radio.bat`**.
- O desde la consola de comandos / PowerShell:
  ```bash
  python ejecutar_radio.py
  ```

---

## 📦 Compilación a Archivo Ejecutable (.exe)

Si deseas generar una versión ejecutable portátil para distribuir o usar sin requerir Python instalado:
1. Haz doble clic en **`compilar_radio.bat`**.
2. El ejecutable compilado se generará en la carpeta `dist\RadioBroadcasterAccesible\`.
