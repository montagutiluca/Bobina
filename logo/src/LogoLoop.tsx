import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "./theme";

const C = theme.colors;

/** Avanzamento 0→1 del passo "da proiettore" all'interno di un loop. */
const useStep = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = frame / durationInFrames;
  const step = interpolate(t, [theme.loop.stepStart, theme.loop.stepEnd], [0, 1], {
    easing: theme.ease.step,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  // respiro continuo: un solo ciclo di seno per loop, quindi senza salti
  const breath = Math.sin(t * Math.PI * 2);
  return { step, breath, t };
};

const REEL = { cx: 112, cy: 106, r: 86 };

const Reel: React.FC<{ rotation: number; breath: number }> = ({ rotation, breath }) => {
  const holes = Array.from({ length: theme.reel.holes }, (_, i) => {
    const a = (i / theme.reel.holes) * Math.PI * 2 - Math.PI / 2;
    return { x: REEL.cx + Math.cos(a) * 49, y: REEL.cy + Math.sin(a) * 49 };
  });
  return (
    <g>
      <defs>
        <radialGradient id="reelFace" cx="38%" cy="32%" r="80%">
          <stop offset="0%" stopColor={C.goldLight} />
          <stop offset="55%" stopColor={C.gold} />
          <stop offset="100%" stopColor="#B9852C" />
        </radialGradient>
        <mask id="reelMask">
          <circle cx={REEL.cx} cy={REEL.cy} r={REEL.r} fill="white" />
          {holes.map((h, i) => (
            <circle key={i} cx={h.x} cy={h.y} r={22} fill="black" />
          ))}
          <circle cx={REEL.cx} cy={REEL.cy} r={9} fill="black" />
        </mask>
        <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation={6 + breath * 1.5} />
        </filter>
      </defs>

      {/* alone che respira */}
      <circle cx={REEL.cx} cy={REEL.cy} r={REEL.r - 4} fill={C.glow} filter="url(#glow)" opacity={0.55 + breath * 0.15} />

      <g transform={`rotate(${rotation} ${REEL.cx} ${REEL.cy})`}>
        <circle cx={REEL.cx} cy={REEL.cy} r={REEL.r} fill="url(#reelFace)" mask="url(#reelMask)" />
        {/* contorni in bronzo: leggibilità sul tema chiaro */}
        <circle cx={REEL.cx} cy={REEL.cy} r={REEL.r - 1.5} fill="none" stroke={C.bronze} strokeWidth={3} />
        <circle cx={REEL.cx} cy={REEL.cy} r={REEL.r - 10} fill="none" stroke={C.bronze} strokeWidth={1.5} opacity={0.55} />
        {holes.map((h, i) => (
          <circle key={i} cx={h.x} cy={h.y} r={22} fill="none" stroke={C.bronze} strokeWidth={2.5} />
        ))}
        <circle cx={REEL.cx} cy={REEL.cy} r={17} fill="none" stroke={C.bronze} strokeWidth={2.5} />
        <circle cx={REEL.cx} cy={REEL.cy} r={9} fill="none" stroke={C.bronze} strokeWidth={2.5} />
        {/* tacca di riferimento: rende visibile la rotazione */}
        <rect x={REEL.cx - 3} y={REEL.cy - 34} width={6} height={10} rx={2} fill={C.bronze} />
      </g>
    </g>
  );
};

const PITCH = 40; // passo di un fotogramma della pellicola

const FilmStrip: React.FC<{ step: number }> = ({ step }) => {
  const shift = -step * PITCH; // avanza di un fotogramma per loop
  const frames = Array.from({ length: 6 }, (_, i) => i);
  const flag = [C.itGreen, C.itWhite, C.itRed];
  return (
    <g transform="translate(78 178) rotate(-9)">
      <defs>
        <clipPath id="stripClip">
          <rect x={0} y={0} width={176} height={44} rx={3} />
        </clipPath>
        <linearGradient id="stripFade" x1="0" x2="1">
          <stop offset="0%" stopColor="white" stopOpacity={1} />
          <stop offset="80%" stopColor="white" stopOpacity={1} />
          <stop offset="100%" stopColor="white" stopOpacity={0} />
        </linearGradient>
        <mask id="stripMask">
          <rect x={0} y={-2} width={176} height={48} fill="url(#stripFade)" />
        </mask>
      </defs>
      <g mask="url(#stripMask)">
        <rect x={0} y={0} width={176} height={44} rx={3} fill={C.film} stroke={C.bronze} strokeWidth={2.5} />
        <g clipPath="url(#stripClip)">
          <g transform={`translate(${shift} 0)`}>
            {frames.map((i) => (
              <g key={i} transform={`translate(${i * PITCH} 0)`}>
                {/* perforazioni */}
                <rect x={6} y={4} width={9} height={6} rx={1.5} fill={C.gold} />
                <rect x={26} y={4} width={9} height={6} rx={1.5} fill={C.gold} />
                <rect x={6} y={34} width={9} height={6} rx={1.5} fill={C.gold} />
                <rect x={26} y={34} width={9} height={6} rx={1.5} fill={C.gold} />
                {/* fotogramma con il tricolore */}
                <g>
                  {flag.map((col, k) => (
                    <rect key={k} x={6 + k * 9.6} y={13} width={9.6} height={18} fill={col} opacity={0.92} />
                  ))}
                  <rect x={6} y={13} width={28.8} height={18} fill="none" stroke={C.filmEdge} strokeWidth={1} />
                </g>
              </g>
            ))}
          </g>
        </g>
      </g>
    </g>
  );
};

export const LogoLoop: React.FC<{ checkBg?: boolean }> = ({ checkBg }) => {
  const { step, breath } = useStep();
  const rotation = step * (360 / theme.reel.holes); // simmetria a 5: loop perfetto
  const svg = (
    <svg width={256} height={256} viewBox="0 0 256 256">
      <FilmStrip step={step} />
      <Reel rotation={rotation} breath={breath} />
    </svg>
  );
  if (!checkBg) return <AbsoluteFill>{svg}</AbsoluteFill>;
  return (
    <AbsoluteFill style={{ flexDirection: "row" }}>
      <div style={{ flex: 1, background: "#121316", overflow: "hidden" }}>
        <div style={{ transform: "scale(0.5)", transformOrigin: "0 0" }}>{svg}</div>
      </div>
      <div style={{ flex: 1, background: "#F6F4EF", overflow: "hidden" }}>
        <div style={{ transform: "scale(0.5)", transformOrigin: "0 0" }}>{svg}</div>
      </div>
    </AbsoluteFill>
  );
};
