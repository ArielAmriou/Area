# web-area

AREA web client: React + TypeScript, built with Vite (React Compiler enabled).

Stack choices: [spikes/frontend/web/DECISION.md](../../spikes/frontend/web/DECISION.md) and [ADR-0003](../../docs/adr/0003-use-react-vite-web-client-stack.md).

## Scripts

```bash
bun install
bun run dev      # dev server
bun run build    # type check + production build
bun run lint     # ESLint
bun run test     # tests (Vitest)
bun run preview  # serve the production build locally
bun run lighthouse  # accessibility check of the production build (run build first, needs Chrome)
```
