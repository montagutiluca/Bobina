import React from "react";
import { Composition } from "remotion";
import { LogoLoop } from "./LogoLoop";
import { theme } from "./theme";

const FPS = 30;

export const Root: React.FC = () => (
  <>
    <Composition
      id="LogoLoop"
      component={LogoLoop}
      durationInFrames={Math.round(theme.loop.seconds * FPS)}
      fps={FPS}
      width={256}
      height={256}
    />
    {/* Anteprima su sfondi chiaro e scuro, solo per la verifica */}
    <Composition
      id="LogoCheck"
      component={LogoLoop}
      durationInFrames={Math.round(theme.loop.seconds * FPS)}
      fps={FPS}
      width={256}
      height={256}
      defaultProps={{ checkBg: true }}
    />
  </>
);
