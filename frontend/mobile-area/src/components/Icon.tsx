import type { ColorValue } from "react-native";
import Svg, { Circle, Path, Rect } from "react-native-svg";

/** Icons of the design, drawn on a 24px grid with a 2px round stroke. */
const icons = {
  // Automations
  bolt: <Path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" />,
  // Services
  grid: (
    <>
      <Rect height={7} rx={2} width={7} x={3} y={3} />
      <Rect height={7} rx={2} width={7} x={14} y={3} />
      <Rect height={7} rx={2} width={7} x={3} y={14} />
      <Rect height={7} rx={2} width={7} x={14} y={14} />
    </>
  ),
  // Activity
  pulse: <Path d="M22 12h-4l-3 9L9 3l-3 9H2" />,
  // Account
  person: (
    <>
      <Circle cx={12} cy={8} r={4} />
      <Path d="M4 21a8 8 0 0 1 16 0" />
    </>
  ),
};

export type IconName = keyof typeof icons;

type Props = { name: IconName; color: ColorValue; size?: number };

/** A decorative icon: give the meaning in text or in the label of its button. */
export function Icon({ name, color, size = 24 }: Props) {
  return (
    <Svg
      aria-hidden
      fill="none"
      height={size}
      stroke={color}
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      viewBox="0 0 24 24"
      width={size}
    >
      {icons[name]}
    </Svg>
  );
}
