"use client";

import { useRouter } from "next/navigation";

const btn =
  "rounded border border-current px-4 py-2 cursor-pointer hover:bg-foreground hover:text-background disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-transparent disabled:hover:text-foreground";

export default function NavButtons({ nb }: { nb: number }) {
  const router = useRouter();

  return (
    <div className="flex gap-2">
      <button className={btn} disabled={nb <= 1} onClick={() => router.push(`/${nb - 1}`)}>
        Prev
      </button>
      <button className={btn} onClick={() => router.push(`/${nb + 1}`)}>
        Next
      </button>
    </div>
  );
}
