import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, useLocation } from "react-router";
import type { CurrentUser } from "../../hooks/useCurrentUser";
import Icon, { type IconName } from "../ui/Icon";
import AccountMenu from "./AccountMenu";
import LanguageSwitch from "./LanguageSwitch";
import Logo from "./Logo";

const navItems: { to: string; label: "layout.automations" | "layout.services"; icon: IconName }[] = [
  { to: "/", label: "layout.automations", icon: "bolt" },
  { to: "/services", label: "layout.services", icon: "grid" },
];

type AppLayoutProps = {
  /** The signed-in account, null while it loads. */
  user: CurrentUser | null;
  /** Narrower main column, for pages with little content. */
  narrow?: boolean;
  /** No column: the page spans the whole width and sets its own spacing (the automation editor). */
  fullWidth?: boolean;
  children: ReactNode;
};

/** Frame of every signed-in page: black top bar with the navigation, then the page column. */
function AppLayout({ user, narrow = false, fullWidth = false, children }: AppLayoutProps) {
  const { t } = useTranslation();
  const { pathname } = useLocation();

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-10 border-b border-bar-line bg-bar text-bar-ink">
        <div className="mx-auto flex max-w-256 flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-2 sm:px-8 sm:py-3">
          <Logo className="text-bar-ink" />
          <nav aria-label={t("layout.mainNavigation")}>
            <ul className="flex gap-1 rounded-[16px] border border-bar-line p-1">
              {navItems.map((item) => {
                const isCurrent = pathname === item.to;
                const label = t(item.label);
                return (
                  <li key={item.to}>
                    <NavLink
                      aria-label={label}
                      className={`inline-flex h-12 min-w-12 items-center justify-center gap-2 rounded-[10px] text-sm font-semibold no-underline ${
                        isCurrent
                          ? "bg-brand pr-4.5 pl-3.5 text-brand-foreground max-sm:px-3"
                          : "px-3 text-bar-muted hover:bg-bar-hover hover:text-bar-ink"
                      }`}
                      data-tip={isCurrent ? undefined : label}
                      end
                      to={item.to}
                    >
                      <Icon name={item.icon} />
                      {isCurrent && <span className="max-sm:hidden">{label}</span>}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </nav>
          <div className="flex items-center gap-2">
            <LanguageSwitch className="text-bar-muted hover:bg-bar-hover hover:text-bar-ink" />
            <AccountMenu user={user} />
          </div>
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
