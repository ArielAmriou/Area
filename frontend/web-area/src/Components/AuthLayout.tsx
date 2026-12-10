import type { ReactNode } from "react";
import Logo from "./Logo";

type AuthLayoutProps = {
  title: string;
  children: ReactNode;
};

function AuthLayout({ title, children }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="mx-auto flex w-full max-w-280 flex-wrap items-center justify-between gap-3 px-8 py-4">
        <Logo />
      </header>
      <main className="flex flex-1 items-start justify-center px-4 pt-6 pb-16">
        <div className="flex w-full max-w-110 flex-col gap-6 rounded-[16px] border-2 border-edge bg-surface p-8 shadow-edge">
          <h1 className="title-highlight w-fit max-w-full px-0.5 text-[40px] leading-11 font-bold tracking-[-0.035em]">{title}</h1>
          {children}
        </div>
      </main>
    </div>
  );
}

export default AuthLayout;
