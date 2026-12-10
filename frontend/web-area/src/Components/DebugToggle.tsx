type DebugToggleProps = {
  /** Name of the view the button switches to. */
  label: string;
  onPress: () => void;
};

/** Development-only button, bottom right, to switch between views of a page. Not rendered in production builds. */
function DebugToggle({ label, onPress }: DebugToggleProps) {
  if (!import.meta.env.DEV) return null;

  return (
    <button
      className="fixed right-4 bottom-4 z-50 h-12 rounded-[10px] border-2 border-dashed border-edge bg-surface px-4 text-sm font-semibold shadow-edge-sm hover:bg-sunken"
      type="button"
      onClick={onPress}
    >
      Debug: {label}
    </button>
  );
}

export default DebugToggle;
