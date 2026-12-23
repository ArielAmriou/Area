// Stroke icons from the AREA design (24×24 grid, drawn with currentColor).
const paths = {
  bolt: ["M13 2 3 14h9l-1 8 10-12h-9l1-8z"],
  grid: [
    "M5 3h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z",
    "M16 3h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z",
    "M5 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2z",
    "M16 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-3a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2z",
  ],
  plus: ["M12 5v14M5 12h14"],
  pencil: ["M17 3a2.8 2.8 0 0 1 4 4L7.5 20.5 2 22l1.5-5.5z"],
  arrowRight: ["M5 12h14M13 6l6 6-6 6"],
  timer: ["M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "M12 9v4l2 2M9 2h6"],
  sparkle: ["M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"],
  failed: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "m15 9-6 6M9 9l6 6"],
  retry: ["M21 12a9 9 0 1 1-2.6-6.4L21 8", "M21 3v5h-5"],
  success: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "m7.5 12 3 3 6-6"],
  scheduled: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 7v5l3 2"],
  paused: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M10 9v6M14 9v6"],
  warning: ["M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z", "M12 9v4M12 17h.01"],
  notConnected: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M8 12h8"],
  logout: ["M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"],
  info: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 16v-4M12 8h.01"],
  arrowLeft: ["M19 12H5M12 19l-7-7 7-7"],
  check: ["m5 12 5 5L20 7"],
  play: ["M7 4v16l13-8z"],
  close: ["M18 6 6 18M6 6l12 12"],
  trash: ["M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"],
  split: ["M16 3h5v5M8 3H3v5", "M12 22v-8.3a4 4 0 0 0-1.2-2.9L3 3", "m15 9 6-6"],
} as const;

export type IconName = keyof typeof paths;

function Icon({ name, small = false }: { name: IconName; small?: boolean }) {
  return (
    <svg
      aria-hidden="true"
      className={small ? "size-4.5 shrink-0" : "size-6 shrink-0"}
      fill="none"
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      viewBox="0 0 24 24"
    >
      {paths[name].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

export default Icon;
