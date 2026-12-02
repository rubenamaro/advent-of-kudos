# Advent of Kudos 🎄

Calendario de adviento para el equipo. Cada día laborable se abren ventanas con personas del equipo (2 por día por defecto) y el resto les deja **kudos**. A medianoche sus fotos se convierten en bolas del árbol de Navidad, y todos los kudos se revelan juntos el día de la revelación.

- **Web:** `public/index.html` (HTML, CSS y JS sin dependencias).
- **API:** `functions/api/[[path]].js` (Cloudflare Pages Functions).
- **Base de datos:** Cloudflare D1. Las tablas se crean solas en la primera petición.

## Cómo funciona

- El organizador entra con una contraseña (`ADMIN_PASSWORD`), añade al equipo (nombre, rol y foto), elige el primer día, cuántas personas salen por día, los días libres, el día de la revelación y la zona horaria.
- Las personas salen en el orden del panel, varias por día (2 por defecto). Los sábados, domingos y días libres no sale nadie (por defecto, el 7 y el 8 de diciembre).
- Se pueden enviar kudos a las personas del día y, si hay día de revelación, también con retraso a las de días anteriores hasta ese día, desde la dirección `/missed` (no se enlaza desde la página principal). Cada navegador deja uno por persona y puede editarlo o retirarlo mientras siga abierto.
- Los mensajes se mantienen ocultos hasta el día de la revelación (por defecto, el 15 de diciembre): el servidor no los envía antes. Si se deja vacío, cada persona ve los suyos la noche después de su día. El organizador los ve siempre.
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
6. Abre `https://<tu-proyecto>.pages.dev`, pulsa **Organizer** abajo del todo, entra con la contraseña y añade al equipo.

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
