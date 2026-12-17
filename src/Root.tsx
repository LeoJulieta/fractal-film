import React from 'react';
import {Composition} from 'remotion';
import {Main} from './Main';
import {Short} from './Short';
import {FPS, TOTAL} from './timeline';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Main"
        component={Main}
        durationInFrames={TOTAL}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{quality: 1}}
      />
      {/* Vertical 1080x1920 con el mismo motor WebGL. durationInFrames = TOTAL
          para poder recortar cualquier tramo con --frames=A-B en el render. */}
      <Composition
        id="Short"
        component={Short}
        durationInFrames={TOTAL}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={{quality: 1, desde: 0}}
      />
    </>
  );
};
