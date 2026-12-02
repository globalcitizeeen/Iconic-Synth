# Galería en Supabase

En claude.ai la página sigue guardando en la base del artifact. Publicada en cualquier otro lado (GitHub Pages, Vercel), guarda en Supabase apenas tenga cargados la dirección y la clave del proyecto.

## 1. Crear el proyecto

1. En [supabase.com](https://supabase.com), **New project** con el plan Free. Elegí la región más cercana a la mayoría de tus visitantes (por ejemplo, São Paulo) y guardá la contraseña de la base en tu gestor de contraseñas.
2. **SQL Editor → New query**: pegá todo [galeria.sql](galeria.sql) y tocá **Run**. Arma la tabla de versiones, la de admins, la carpeta pública de fotos y las reglas.
3. **Authentication → Sign In / Providers**: activá **Allow anonymous sign-ins** y guardá. Sin esto nadie puede guardar.
4. **Project Settings → API Keys**: copiá la **Project URL** y la **publishable key** (en proyectos viejos se llama *anon*). Son públicas a propósito; las reglas de la base protegen los datos. La *secret* o *service_role* no va nunca en la página.
5. En `taller-model-d.html`, completá la línea `const SUPABASE = {url: '', key: ''};` con esos dos valores.

## 2. Pasar los 6 ejemplos (opcional)

1. **Storage → gallery → Create folder** `examples` y subí ahí las 12 fotos de [ejemplos/examples](ejemplos/examples).
2. **SQL Editor**: pegá [ejemplos/ejemplos.sql](ejemplos/ejemplos.sql) y tocá **Run**.

## 3. Armar el sitio

El sitio son dos archivos: `index.html` y `model-d.json`. Desde la carpeta del proyecto:

```bash
mkdir -p sitio && { echo '<!doctype html>'; cat taller-model-d.html; } > sitio/index.html && cp model-d.json sitio/
```

Después subí el contenido de `sitio/` al repositorio que publica GitHub Pages o Vercel.

## 4. Hacerte admin

Los admins ven «Borrar» en todas las versiones.

1. En el sitio publicado, desde tu navegador, guardá una versión con un nombre que reconozcas.
2. En **SQL Editor**, cambiá `TU NOMBRE` por ese nombre y corré:

   ```sql
   insert into public.admins (uid)
   select uid from public.builds where author = 'TU NOMBRE' order by created_at desc limit 1;
   ```
3. Recargá la página.

Vale para ese navegador: si borrás sus datos o entrás desde otro, repetí los pasos. Sin ser admin también podés borrar desde el panel: **Table Editor → builds** para la fila y **Storage → gallery** para sus dos fotos.

## Límites

- Plan gratis: 1 GB de fotos (unas 4.000 versiones de 250 KB) y 5 GB de descarga por mes. Si se pasa, Supabase avisa y limita; no cobra.
- Si pasa una semana sin visitas, Supabase pausa el proyecto y la galería dice «no está disponible ahora». Se reactiva desde el panel con **Restore**, sin perder nada.
- Cada visitante puede guardar hasta 10 versiones por hora; después ve «Probá de nuevo en un rato».
