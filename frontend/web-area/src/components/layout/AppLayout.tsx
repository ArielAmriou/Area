import type { ReactNode } from "react";
import { NavLink, useLocation } from "react-router";
import Icon, { type IconName } from "../ui/Icon";
import Logo from "./Logo";

const navItems: { to: string; label: string; icon: IconName }[] = [
  { to: "/", label: "Automations", icon: "bolt" },
  { to: "/services", label: "Services", icon: "grid" },
];

type AppLayoutProps = {
  initials: string;
  /** Narrower main column, for pages with little content. */
  narrow?: boolean;
  /** No column: the page spans the whole width and sets its own spacing (the automation editor). */
  fullWidth?: boolean;
  children: ReactNode;
};

/** Frame of every signed-in page: black top bar with the navigation, then the page column. */
function AppLayout({ initials, narrow = false, fullWidth = false, children }: AppLayoutProps) {
  const { pathname } = useLocation();

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-10 border-b border-bar-line bg-bar text-bar-ink">
        <div className="mx-auto flex max-w-256 flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-2 sm:px-8 sm:py-3">
          <Logo className="text-bar-ink" />
          <nav aria-label="Main navigation">
            <ul className="flex gap-1 rounded-[16px] border border-bar-line p-1">
              {navItems.map((item) => {
                const isCurrent = pathname === item.to;
                return (
                  <li key={item.to}>
                    <NavLink
                      aria-label={item.label}
                      className={`inline-flex h-12 min-w-12 items-center justify-center gap-2 rounded-[10px] text-sm font-semibold no-underline ${
                        isCurrent
                          ? "bg-brand pr-4.5 pl-3.5 text-brand-foreground max-sm:px-3"
                          : "px-3 text-bar-muted hover:bg-bar-hover hover:text-bar-ink"
                      }`}
                      data-tip={isCurrent ? undefined : item.label}
                      end
                      to={item.to}
                    >
                      <Icon name={item.icon} />
                      {isCurrent && <span className="max-sm:hidden">{item.label}</span>}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </nav>
          <NavLink
            aria-label="Account"
            className="tip-end grid size-12 shrink-0 place-items-center rounded-full border border-bar-line bg-bar-hover text-sm font-bold text-bar-ink no-underline"
            data-tip="Account"
            to="/account"
          >
            {initials}
          </NavLink>
        </div>
      </header>
      {fullWidth ? (
        <main className="flex grow flex-col">{children}</main>
      ) : (
        <main
          className={`mx-auto flex w-full flex-col gap-6 px-4 pt-8 pb-14 sm:px-8 sm:pt-10 sm:pb-16 ${narrow ? "max-w-220" : "max-w-256"}`}
        >
          {children}
        </main>
      )}
    </div>
  );
}

export default AppLayout;
