#!/usr/bin/env bash
# Construye el HTML del artefacto (un solo archivo) a partir de ../DashboardCreditos.jsx.
# Uso: ./construir.sh <carpeta de trabajo>   -> deja <carpeta>/creditos-vivienda.html
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
cd "$OUT"
[ -d node_modules/tailwindcss ] || { npm init -y >/dev/null; npm i --silent esbuild@0.23.1 tailwindcss@3.4.17; }
python3 "$AQUI/adaptar.py" "$AQUI/../DashboardCreditos.jsx" app.jsx
NODE_PATH="$OUT/node_modules" node "$AQUI/colores.js" "$OUT"
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\nbody{background:rgb(var(--c-slate-100));}\n' > in.css
npx tailwindcss -c tailwind.config.js -i in.css -o tw.css --minify 2>/dev/null
npx esbuild app.jsx --loader:.jsx=jsx --jsx=transform --minify --target=es2020 --outfile=app.js --log-level=warning
{
  cat "$AQUI/cabecera.html"
  echo '<style>'; cat vars.css tw.css
  printf '\nbody{color:rgb(var(--c-slate-900))}\n@media (prefers-reduced-motion: reduce){*{transition:none!important;animation:none!important}}\n</style>\n'
  cat "$AQUI/scripts.html"
  echo '<script>'; cat app.js; echo '</script>'
} > creditos-vivienda.html
echo "$OUT/creditos-vivienda.html"
