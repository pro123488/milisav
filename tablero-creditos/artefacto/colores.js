// Genera la paleta de Tailwind como variables CSS, con la escala invertida en modo oscuro.
// Uso: node colores.js <carpeta de salida>  (escribe vars.css y tailwind.config.js)
const fs = require('fs');
const path = require('path');
const colors = require('tailwindcss/colors');

const out = process.argv[2];
const hues = ['slate', 'stone', 'sky', 'amber', 'indigo', 'rose', 'emerald', 'violet', 'fuchsia', 'orange', 'cyan', 'green', 'blue'];
const shades = ['50', '100', '200', '300', '400', '500', '600', '700', '800', '900', '950'];
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)).join(' ');

let light = '--c-white:255 255 255;';
let dark = '--c-white:22 32 50;';
const cfgColors = { transparent: 'transparent', current: 'currentColor', black: '#000', white: 'rgb(var(--c-white) / <alpha-value>)' };
for (const h of hues) {
  cfgColors[h] = {};
  shades.forEach((s, i) => {
    cfgColors[h][s] = `rgb(var(--c-${h}-${s}) / <alpha-value>)`;
    light += `--c-${h}-${s}:${rgb(colors[h][s])};`;
    dark += `--c-${h}-${s}:${rgb(colors[h][shades[10 - i]])};`;
  });
}
// Fondo de página en oscuro un poco más oscuro que las tarjetas.
dark = dark.replace(/--c-slate-100:[^;]*;/, '--c-slate-100:11 17 32;');

fs.writeFileSync(path.join(out, 'vars.css'), `:root{${light}}\n@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){${dark}color-scheme:dark}}\n:root[data-theme="dark"]{${dark}color-scheme:dark}\n`);
fs.writeFileSync(
  path.join(out, 'tailwind.config.js'),
  `module.exports=${JSON.stringify({
    content: [path.join(out, 'app.jsx')],
    theme: { colors: cfgColors, extend: { fontFamily: { sans: ['"Plus Jakarta Sans"', 'ui-sans-serif', 'system-ui', '-apple-system', '"Segoe UI"', 'sans-serif'] } } },
  })};`,
);
