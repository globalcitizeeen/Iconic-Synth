# Publicar en Vercel

Esta Mac no tiene git ni Node. Lo más simple es subir los archivos a GitHub desde el navegador y que Vercel publique desde ahí: no hace falta instalar nada, y cada vez que reemplazás un archivo en GitHub, Vercel publica solo.

## 1. Armar el sitio

Desde la carpeta del proyecto:

```bash
bash vercel/armar-sitio.sh
```

Deja en `sitio/` los tres archivos que se publican: `index.html`, `model-d.json` y `favicon.svg`. Si `const SUPABASE` está vacío, avisa: el sitio anda, pero la galería no guarda (ver [supabase/LEEME.md](../supabase/LEEME.md), pasos 1 a 5).

Para probarlo antes de subirlo: en Claude, la vista previa «sitio» de `.claude/launch.json` sirve esa carpeta.

## 2. Subirlo a GitHub (una sola vez)

1. En [github.com/new](https://github.com/new), un repositorio nuevo. Puede ser privado. Sin README ni nada más.
2. En la página del repositorio vacío, **uploading an existing file**: arrastrá los tres archivos de `sitio/` y tocá **Commit changes**.

## 3. Conectarlo a Vercel (una sola vez)

1. En [vercel.com](https://vercel.com), cuenta con el plan **Hobby** (gratis), entrando con GitHub.
2. **Add New → Project** e **Import** del repositorio. La primera vez pide permiso para ver tus repositorios de GitHub.
3. **Framework Preset: Other**, sin comando de build. **Deploy**.
4. En un minuto queda publicado en una dirección `algo.vercel.app`.

## 4. Dominio

**Project → Settings → Domains → Add** y escribí el dominio.

- Si lo comprás ahí mismo, Vercel lo configura solo.
- Si lo compraste en otro lado, Vercel te muestra los registros DNS que hay que cargar en ese registrador. El certificado (https) lo pone Vercel.

Sumá también la versión con `www` y que una redirija a la otra.

## Actualizar el sitio

1. `bash vercel/armar-sitio.sh`
2. En el repositorio de GitHub: **Add file → Upload files**, arrastrá los archivos de `sitio/` (reemplazan a los anteriores) y **Commit changes**.
3. Vercel publica la versión nueva en un minuto.

Alcanza con subir `index.html` si solo cambió el configurador. `model-d.json` cambia muy de vez en cuando.
