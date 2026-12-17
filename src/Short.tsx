import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, staticFile} from 'remotion';
import {GLCanvas} from './components/GLCanvas';
import {makeFilmScene} from './lib/filmScene';
import {TOTAL} from './timeline';

// staticFile funciona en local, Colab, Kaggle y GitHub Actions (sin servidor local)
const M = staticFile('music.wav');

export type ShortProps = {
  /** Resolución interna del raymarch (1 = 1080p completo). */
  quality?: number;
  /**
   * Frame del tramo de la película que se usa como fondo:
   * 0 = apertura (órbita Mandelbulb), 300 = morfo 0→1, 630 = morfo 1→2,
   * 960 = morfo 2→3. Permite que cada Short tenga un mundo distinto.
   */
  desde?: number;
};

/**
 * Composición VERTICAL 1080x1920 para Shorts / Reels / TikTok.
 *
 * Usa el MISMO motor WebGL fractal que `Main` (la calidad original de la
 * sesión), solo cambia el encuadre. No hizo falta tocar ningún shader:
 * el rayo se calcula con `uv = (fragCoord*2 - uRes) / uRes.y`, que ya es
 * correcto en cualquier aspecto → el vertical conserva el encuadre vertical
 * y recorta en horizontal.
 *
 * Sin `CardFinal`: la tarjeta "INFINITO" es de la película larga y taparía
 * el fondo de un Short.
 */
export const Short: React.FC<ShortProps> = ({quality = 1, desde = 0}) => {
  const inicio = Math.min(Math.max(0, Math.floor(desde)), Math.max(0, TOTAL - 1));
  const scene = useMemo(() => makeFilmScene(inicio), [inicio]);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <GLCanvas scene={scene} scale={quality} />
      <Audio src={M} volume={0.9} />
    </AbsoluteFill>
  );
};
