// Class lists shared by several components, from the AREA "Signal" identity.

/** The page title (h1): large, tight, on a yellow highlighter band. One per page. */
export const pageTitle =
  "title-highlight w-fit max-w-full px-0.5 text-[40px] leading-11 font-bold tracking-[-0.035em] max-sm:text-[32px] max-sm:leading-9";

/** The one main action of a screen: yellow, ink edge and offset shadow. */
export const primaryButton =
  "inline-flex h-12 items-center justify-center gap-2 rounded-[10px] border-2 border-edge bg-brand px-6 text-sm font-semibold text-brand-foreground no-underline shadow-edge-sm hover:brightness-94";

/** A secondary action: surface fill, ink edge. */
export const secondaryButton = "h-12 rounded-[10px] border-2 border-edge text-sm font-semibold";

/** A 48px square icon-only link or button. Add data-tip and aria-label with the same words. */
export const iconButton =
  "inline-grid size-12 shrink-0 place-items-center rounded-[10px] text-foreground no-underline hover:bg-sunken";

/** Cards and lists: ink edge and offset shadow. */
export const surface = "rounded-[16px] border-2 border-edge bg-surface shadow-edge";
