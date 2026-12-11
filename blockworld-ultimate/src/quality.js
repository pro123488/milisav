// Calidad automática: si el juego va lento (pocos FPS durante unos segundos) baja la resolución interna de render, y si
// sobra rendimiento la vuelve a subir hasta la de partida. Solo lógica (el juego aplica la escala al renderizador).
export const MIN_SCALE = 0.5;

export class AutoQuality {
  /** @param max escala máxima (la de partida: densidad de la pantalla limitada) */
  constructor(max) { this.max = max; this.low = 0; this.high = 0; }
  /**
   * Una muestra de FPS (cada 0,5 s) y la escala actual. Devuelve la escala nueva o null si no hay que cambiarla:
   * por debajo de 24 FPS durante 2 s → −20 %; por encima de 50 FPS durante 10 s → +15 % (sin pasar de la de partida).
   */
  sample(fps, cur) {
    if (fps < 24) { this.low++; this.high = 0; } else if (fps >= 50) { this.high++; this.low = 0; } else { this.low = 0; this.high = 0; }
    const r = (v) => Math.round(v * 100) / 100;
    if (this.low >= 4 && cur > MIN_SCALE + 0.01) { this.low = 0; return Math.max(MIN_SCALE, r(cur * 0.8)); }
    if (this.high >= 20 && cur < this.max - 0.01) { this.high = 0; return Math.min(this.max, r(cur * 1.15)); }
    return null;
  }
}
