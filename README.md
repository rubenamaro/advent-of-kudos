# Advent of Kudos 🎄

Calendario de adviento para el equipo. Cada día laborable se abren ventanas con personas del equipo (2 por día por defecto) y el resto les deja **kudos**. A medianoche sus fotos se convierten en bolas del árbol de Navidad, y todos los kudos se revelan juntos cuando el organizador los desenvuelve a mano.

- **Web:** `public/index.html` (el calendario), `public/wrapped.html` (la presentación, en `/wrapped`) y `public/print.html` (las tarjetas para imprimir, en `/print`). HTML, CSS y JS sin dependencias.
- **API:** `functions/api/[[path]].js` (Cloudflare Pages Functions).
- **Base de datos:** Cloudflare D1. Las tablas se crean solas en la primera petición.

## Cómo funciona

- El organizador entra con una contraseña (`ADMIN_PASSWORD`), añade al equipo (nombre, rol y foto), elige el primer día, cuántas personas salen por día, los días libres y la zona horaria.
- Las personas salen en el orden del panel, varias por día (2 por defecto). Los sábados, domingos y días libres no sale nadie (por defecto, el 7 y el 8 de diciembre).
- Se pueden enviar kudos a las personas del día y, con retraso, a las de días anteriores desde la dirección `/missed` (no se enlaza desde la página principal). Cada navegador deja uno por persona y puede editarlo o retirarlo hasta la revelación.
- Los mensajes están ocultos hasta que el organizador pulsa **Unwrap all kudos** en su panel: el servidor no los envía antes, y desde ese momento ya no se puede escribir. Se puede deshacer con **Wrap them again**. El organizador los ve siempre.
- **`/wrapped`**: presentación a pantalla completa estilo *Spotify Wrapped*, con una diapositiva por persona y una frase que resume sus kudos. Se avanza con → o la barra espaciadora (o tocando la pantalla) y `F` pone pantalla completa. El organizador escribe las frases en *Edit the lines*, o pide a la IA con *Suggest lines* tres frases que resumen lo que más repiten sus kudos (también muestra esos temas y qué IA las escribió) (ver abajo); si una queda vacía, se muestran las palabras más repetidas.
  - **Exportar a Google Slides:** en `/wrapped`, como organizador, pulsa *Export for Google Slides*. Eliges cuántas personas van en cada presentación (o mueves a cada una a mano) y descargas un `.pptx` por presentación. La primera lleva la portada, las estadísticas del equipo y sus personas; las demás, la portada y sus personas. Cada diapositiva es una imagen 1920×1080 y las notas del orador llevan la frase de cada persona. En Google Slides: *Archivo → Importar diapositivas → Subir*.
  - **Música:** `public/audio/kudos-wrapped-music.mp3`, un bucle original y animado de unos 55 segundos (electrónica rápida a 140 BPM, estilo intro de videojuego, con gancho de sintetizador y dos subidas) (generado con `tools/jingle.py`, sin samples). Se sube a Drive y se inserta en la portada de cada presentación con *Insertar → Audio*: reproducción automática, sin «Detener al cambiar de diapositiva» y en bucle.
  - Las librerías del exportador (PptxGenJS y html-to-image, ambas MIT) están en `public/vendor/`.
- **`/print`**: postales de Navidad para imprimir. Por defecto, una hoja A4 horizontal **a doble cara** por persona: por fuera, la contraportada (sello del Polo Norte, trineo y código de barras) a la izquierda y la portada (regalo con lazo y etiqueta con su nombre) a la derecha; por dentro, la carta entera con el medidor, el sello «100% Nice» y todos sus kudos en letra manuscrita. Se dobla por la mitad. En *Format* siguen la versión a una cara, la tarjeta A5 anterior y el certificado. La letra se ajusta sola para que todo quepa. El botón **⬇ Download PDF** genera un PDF ya montado (una imagen a página completa por cara, unos 280 ppp), igual en todos los navegadores: es lo más fiable para imprimir o llevar a una imprenta. Usa `public/vendor/jspdf-4.2.1.umd.min.js` (licencia MIT).
  - **Cómo imprimirlas:** a doble cara, en horizontal y con «girar por el borde corto». La primera página de cada persona es el exterior y la segunda el interior; después se dobla por las marcas. Sin impresora a doble cara: imprime las páginas impares, vuelve a meter las hojas en la bandeja e imprime las pares.
  - En «Format» se puede elegir también el formato anterior: un «certificado de la Lista de Buenos» en un A4 vertical por persona.
- Antes de la revelación, `/wrapped` y `/print` solo funcionan para el organizador (con la sesión iniciada en ese navegador), para poder prepararlos.
- La página se actualiza sola cada 30 segundos.

## Puesta en marcha en Cloudflare

1. **Base de datos D1.** En el panel de Cloudflare → *Storage & Databases → D1 SQL Database* → *Create* → nombre `advent-of-kudos`.
2. **Proyecto de Pages.** *Workers & Pages* → *Create* → pestaña **Pages** → *Import an existing Git repository* → elige este repositorio.
   - *Framework preset:* `None`
   - *Build command:* (vacío)
   - *Build output directory:* `public`
   - Pulsa *Save and Deploy*.
3. **Conectar la base de datos.** En el proyecto → *Settings → Bindings* → *Add* → *D1 database*:
   - *Variable name:* `DB`
   - *D1 database:* `advent-of-kudos`
4. **Contraseña del organizador.** *Settings → Variables and Secrets* → *Add* → tipo **Secret**, nombre `ADMIN_PASSWORD`, valor la contraseña que quieras.
5. **Volver a desplegar** para que se apliquen los cambios: *Deployments* → en el último despliegue, menú `⋯` → *Retry deployment*.
6. *(Opcional)* **IA para las frases del Wrapped.** La mejor opción es Claude: *Settings → Variables and Secrets* → *Add* → tipo **Secret**, nombre `ANTHROPIC_API_KEY`, con una clave de la consola de Anthropic (unos céntimos para todo el equipo). Alternativa gratuita y de menos calidad: *Settings → Bindings* → *Add* → *Workers AI*, nombre de variable `AI`. También vale OpenAI: secreto `OPENAI_API_KEY` (y, si quieres otro modelo, una variable `OPENAI_MODEL`; por defecto `gpt-4.1`). Se prueban en este orden: Claude, OpenAI y Workers AI; si uno falla se pasa al siguiente. Después, vuelve a desplegar. Para comprobarlo, pulsa *Suggest lines* en `/wrapped`: debajo de las propuestas pondrá «Written by Claude.»
7. Abre `https://<tu-proyecto>.pages.dev`, pulsa **Organizer** abajo del todo, entra con la contraseña y añade al equipo.

### Opcional: acceso solo para el equipo (Cloudflare Access)

Sin esto la web es pública y cada persona escribe su nombre al dejar kudos. Para que solo entre tu equipo y quede registrado su email verificado:

1. *Zero Trust → Access → Applications → Add an application → Self-hosted*, con el dominio `<tu-proyecto>.pages.dev` y una política que permita los emails (o el dominio) de tu equipo. Gratis hasta 50 usuarios.
2. En Pages → *Settings → Variables and Secrets* añade la variable `TRUST_ACCESS` = `1` y vuelve a desplegar.

Activa `TRUST_ACCESS` **solo** con Access configurado: sin Access, cualquiera podría hacerse pasar por otro email.

## Desarrollo local

```sh
npm install
npm run dev   # http://localhost:8788 · contraseña de organizador: letmein
```

Usa una base de datos D1 local (carpeta `.wrangler/`, ignorada por git).
