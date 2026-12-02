#!/bin/bash
# Arma la carpeta sitio/ para subir a Vercel: index.html, model-d.json y favicon.svg.
# Se corre desde la carpeta del proyecto: bash vercel/armar-sitio.sh
set -euo pipefail
cd "$(dirname "$0")/.."

src=taller-model-d.html
out=sitio

rm -rf "$out"
mkdir -p "$out"

# index.html: el configurador con <!doctype html> adelante (en claude.ai lo agrega la plataforma),
# más el ícono de la pestaña y una descripción para buscadores, justo después del <title>.
{
  head -c 64 "$src" | grep -qi '<!doctype' || printf '<!doctype html>\n'
  perl -0pe 's#</title>#</title>\n<link rel="icon" href="favicon.svg" type="image/svg+xml">\n<meta name="description" content="Un ícono. Infinitas interpretaciones. Armá tu propia versión del sintetizador en 3D.">#' "$src"
} > "$out/index.html"
grep -q 'favicon.svg' "$out/index.html" || { echo "No encontré </title> en $src; el sitio quedó sin ícono." >&2; exit 1; }

cp model-d.json "$out/"
cp vercel/favicon.svg "$out/"

if grep -qF "const SUPABASE = {url: ''" "$src"; then
  echo "Ojo: const SUPABASE está vacío. Publicado así, la galería no guarda versiones (ver supabase/LEEME.md)."
fi

echo "Listo: $out/ ($(du -sh "$out" | cut -f1))"
ls -1 "$out"
