# Publicar en Vercel

El proyecto entero está en el repositorio público de GitHub [globalcitizeeen/Iconic-Synths](https://github.com/globalcitizeeen/Iconic-Synths), y Vercel publica la carpeta `sitio/` de ese repositorio. Los cambios se suben a la rama `develop`; Vercel publica producción desde `main`, cuando un pull request pasa develop a main.

## 1. Armar el sitio

Desde la carpeta del proyecto:

```bash
bash vercel/armar-sitio.sh
```

Deja en `sitio/` los tres archivos que se publican: `index.html`, `model-d.json` y `favicon.svg`. Si `const SUPABASE` está vacío, avisa: el sitio anda, pero la galería no guarda (ver [supabase/LEEME.md](../supabase/LEEME.md), pasos 1 a 5).

Para probarlo antes de subirlo: en Claude, la vista previa «sitio» de `.claude/launch.json` sirve esa carpeta.

## 2. Subirlo a GitHub

Esta Mac no tiene git. Se sube con la herramienta oficial de GitHub (`gh`, en `~/.local/bin`, ya conectada a la cuenta) y un script:

```bash
ruby github/subir.rb "Qué cambió"
```

Sube solo los archivos que cambiaron, borra del repositorio los que ya no están en la carpeta (respeta `.gitignore`) y deja todo en un commit nuevo en `main`. Si la sesión de `gh` se venciera: `~/.local/bin/gh auth login --web`.

## 3. Conectarlo a Vercel (una sola vez)

1. En [vercel.com](https://vercel.com), cuenta con el plan **Hobby** (gratis), entrando con GitHub.
2. **Add New → Project** e **Import** del repositorio **Iconic-Synths**. La primera vez pide permiso para ver tus repositorios de GitHub.
3. **Framework Preset: Other**. En **Root Directory** tocá **Edit** y elegí **sitio**. Sin comando de build. **Deploy**.
4. En un minuto queda publicado en `iconic-synth.vercel.app` (o parecido, si ese nombre ya está tomado).

## 4. Dominio

**Project → Settings → Domains → Add** y escribí el dominio.

- Si lo comprás ahí mismo, Vercel lo configura solo.
- Si lo compraste en otro lado, Vercel te muestra los registros DNS que hay que cargar en ese registrador. El certificado (https) lo pone Vercel.

Sumá también la versión con `www` y que una redirija a la otra.

## Actualizar el sitio

1. `bash vercel/armar-sitio.sh`
2. `ruby github/subir.rb "Qué cambió"`
3. Vercel publica la versión nueva en un minuto.

Cada subida publica lo que haya en `sitio/` en ese momento: si otra sesión está a mitad de un cambio en el configurador, esperá a que termine antes de armar el sitio y subirlo.
