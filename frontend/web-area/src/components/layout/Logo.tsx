import { Link as RouterLink } from "react-router";

function Logo({ className = "text-foreground" }: { className?: string }) {
  return (
    <RouterLink
      className={`inline-flex min-h-12 items-center gap-2 text-[21px] font-bold tracking-tight no-underline ${className}`}
      to="/"
    >
      <svg aria-hidden="true" className="size-8 shrink-0" viewBox="0 0 40 40">
        <rect className="fill-brand" height="40" rx="12" width="40" />
        <path
          className="stroke-brand-foreground"
          d="M10.5 30 20 10.5l5.1 10.5"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={4}
        />
        <path
          className="fill-brand-foreground stroke-brand-foreground"
          d="M22.8 26.5 30.9 22.6 30.1 31.3z"
          strokeLinejoin="round"
          strokeWidth={1.5}
        />
      </svg>
      area
    </RouterLink>
  );
}

export default Logo;
