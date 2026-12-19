// theme.ts: unica fonte di colori, easing e tempi del logo Bobina.
import { Easing } from "remotion";

export const theme = {
  colors: {
    gold: "#E8B04B",       // accento del tema scuro
    goldLight: "#F6D58E",  // riflesso sul bordo della bobina
    bronze: "#5C3F0E",     // contorno: rende l'icona leggibile anche sul tema chiaro
    film: "#2A2520",       // pellicola
    filmEdge: "#4A4036",
    glow: "rgba(232, 176, 75, 0.45)",
    itGreen: "#009246",
    itWhite: "#F4F5F0",
    itRed: "#CE2B37",
  },
  ease: {
    out: Easing.bezier(0.16, 1, 0.3, 1),
    inOut: Easing.bezier(0.83, 0, 0.17, 1),
    // passo "da proiettore": parte deciso e si ferma morbido (croce di Malta)
    step: Easing.bezier(0.55, 0, 0.2, 1),
  },
  loop: {
    seconds: 2,
    stepStart: 0.25, // frazione del loop in cui parte il passo
    stepEnd: 0.8,    // frazione del loop in cui il passo è concluso
  },
  reel: { holes: 5 },
} as const;
