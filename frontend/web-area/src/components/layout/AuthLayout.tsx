import type { ReactNode } from "react";
import LanguageSwitch from "./LanguageSwitch";
import Logo from "./Logo";
import { pageTitle, surface } from "../ui/styles";

type AuthLayoutProps = {
  title: string;
  children: ReactNode;
};

function AuthLayout({ title, children }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="mx-auto flex w-full max-w-280 flex-wrap items-center justify-between gap-3 px-8 py-4">
        <Logo />
        <LanguageSwitch className="hover:bg-sunken" />
      </header>
      <main className="flex flex-1 items-start justify-center px-4 pt-6 pb-16">
        <div className={`${surface} flex w-full max-w-110 flex-col gap-6 p-8 max-sm:p-4`}>
          <h1 className={pageTitle}>{title}</h1>
          {children}
        </div>
      </main>
    </div>
  );
}

export default AuthLayout;
