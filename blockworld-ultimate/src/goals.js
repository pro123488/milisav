// Objetivo guía: la siguiente meta según los logros que faltan, con una pista concreta. Se ve en el HUD (no en Creativo)
// y enseña lo que tiene el juego: madera → herramientas → aldea → hierro → santuarios y jefes → Dimensión Oscura.
// Cada meta: [logro, pista con teclado y ratón, pista táctil (si cambia)].
export const GOALS = [
  ['tronco', 'Mantén el clic izquierdo sobre un tronco para conseguir madera', 'Mantén el dedo quieto sobre un tronco para conseguir madera'],
  ['mesa', 'Abre el inventario (E), haz tablones y fabrica una mesa de trabajo', 'Abre el inventario (🎒), haz tablones y fabrica una mesa de trabajo'],
  ['pico', 'Coloca la mesa de trabajo, úsala y fabrica un pico de madera'],
  ['adoquin', 'Pica piedra con el pico para conseguir adoquín'],
  ['aldea', 'Visita una aldea: fabrica una brújula de aldeas o usa /localizar aldea'],
  ['comercio', 'Comercia con un aldeano (clic derecho sobre él)', 'Comercia con un aldeano (tócalo)'],
  ['horno', 'Fabrica un horno con 8 adoquines'],
  ['hierro', 'Busca mineral de hierro en las cuevas y fúndelo en el horno'],
  ['armadura', 'Fabrica o encuentra una pieza de armadura'],
  ['dormir', 'Duerme en una cama de noche (o en una casa de la aldea)'],
  ['cristal', 'Encuentra cristal en las cuevas profundas'],
  ['santuario', 'Encuentra un santuario de jefe: /localizar santuario'],
  ['cazajefes', 'Derrota a los cuatro jefes de los santuarios (mira el bestiario)'],
  ['portal', 'Fabrica la Llave umbría y el Núcleo de portal y cruza a la Dimensión Oscura'],
  ['ciudadela', 'Encuentra la Ciudadela del Soberano: /localizar ciudadela'],
  ['jefe_soberano', 'Derrota al Soberano de la Dimensión Oscura'],
];

/** La primera meta pendiente ({id, text, n, total}) o null si ya están todas. `has` = logros conseguidos (Set). */
export function nextGoal(has, touch = false) {
  for (let i = 0; i < GOALS.length; i++) {
    const [id, text, touchText] = GOALS[i];
    if (!has.has(id)) return { id, text: (touch && touchText) || text, n: i + 1, total: GOALS.length };
  }
  return null;
}
