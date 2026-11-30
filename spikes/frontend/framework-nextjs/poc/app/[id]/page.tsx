import { Suspense } from "react";
import { notFound } from "next/navigation";
import NavButtons from "./nav-buttons";

export default function Page(props: PageProps<"/[id]">) {
  return (
    <Suspense fallback={<p>Loading...</p>}>
      <Content params={props.params} />
    </Suspense>
  );
}

async function Content({ params }: { params: PageProps<"/[id]">["params"] }) {
  const { id } = await params;
  const nb = Number(id);
  if (!Number.isInteger(nb) || nb < 1) notFound();

  return (
    <div>
      <h1>Page {nb}</h1>
      <NavButtons nb={nb} />
    </div>
  );
}
