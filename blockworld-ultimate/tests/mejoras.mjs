// Pruebas de las mejoras de jugabilidad: objetivo guía y calidad automática. node --import ./tests/support/hooks.mjs tests/mejoras.mjs
import assert from 'node:assert/strict';
import { GOALS, nextGoal } from '../src/goals.js';
import { AutoQuality, MIN_SCALE } from '../src/quality.js';
import { ACHIEVEMENTS } from '../src/achievements.js';

let passed = 0;
const test = (name, fn) => {
  try { fn(); passed++; console.log('  ok   ' + name); }
  catch (e) { console.log('  FAIL ' + name + '\n       ' + (e && e.stack ? e.stack.split('\n').slice(0, 4).join('\n       ') : e)); process.exitCode = 1; }
};

test('objetivo guía: sigue el orden, usa la pista táctil y termina', () => {
  for (const [id] of GOALS) assert.ok(ACHIEVEMENTS.some((a) => a.id === id), 'logro inexistente: ' + id);
  const has = new Set();
  assert.equal(nextGoal(has).id, 'tronco');
  assert.match(nextGoal(has, true).text, /dedo/);
  has.add('tronco'); has.add('pico'); // se pueden saltar metas: la primera que falte
  assert.equal(nextGoal(has).id, 'mesa');
  for (const [id] of GOALS) has.add(id);
  assert.equal(nextGoal(has), null);
});
test('calidad automática: baja si va lento, no baja del mínimo y vuelve a subir si sobra', () => {
  const q = new AutoQuality(1.5);
  let s = 1.5, changes = 0;
  for (let i = 0; i < 3; i++) assert.equal(q.sample(15, s), null, 'espera 2 s antes de bajar');
  s = q.sample(15, s); assert.equal(s, 1.2);
  for (let i = 0; i < 40; i++) { const r = q.sample(10, s); if (r) { s = r; changes++; } }
  assert.equal(s, MIN_SCALE); assert.ok(changes >= 2);
  assert.equal(q.sample(10, s), null);
  for (let i = 0; i < 20; i++) assert.equal(q.sample(35, s), null, 'a 35 FPS no cambia');
  let up = null; for (let i = 0; i < 20; i++) up = q.sample(60, s) || up;
  assert.ok(up > s && up <= 1.5);
});
console.log(`\n${passed} pruebas correctas`);
