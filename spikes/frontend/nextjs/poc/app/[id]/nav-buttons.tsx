"use client";

import { useRouter } from "next/navigation";
import DraggableButton from "./draggable-button";

const btn =
  "rounded border border-current px-4 py-2 cursor-grab active:cursor-grabbing select-none hover:bg-foreground hover:text-background disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-transparent disabled:hover:text-foreground";

export default function NavButtons({ nb }: { nb: number }) {
  const router = useRouter();

  return (
    <div className="flex gap-2">
      <DraggableButton dragId="prev" className={btn} disabled={nb <= 1} onClick={() => router.push(`/${nb - 1}`)}>
        Prev
      </DraggableButton>
      <DraggableButton dragId="next" className={btn} onClick={() => router.push(`/${nb + 1}`)}>
        Next
      </DraggableButton>
    </div>
  );
}
