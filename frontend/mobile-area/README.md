# mobile-area

AREA mobile client: React Native + Expo (TypeScript), with [Expo Router](https://docs.expo.dev/router/introduction) file-based routing.

Stack choices: [spikes/frontend/mobile/DECISION.md](../../spikes/frontend/mobile/DECISION.md) and [ADR-0006](../../docs/adr/0006-use-react-native-expo-mobile-client-stack.md).

## Scripts

```bash
bun install
bun run start      # Expo dev server
bun run android    # open on an Android emulator / device
bun run ios        # open on an iOS simulator
bun run web        # open in the browser
bun run lint       # ESLint (expo lint)
bun run test       # tests (Jest)
bunx tsc --noEmit  # type check
```

Add dependencies with `bunx expo install <package>` (not `bun add`): it picks versions compatible with the Expo SDK.

Screens and layouts live in `src/app/`; the rest of the app code goes elsewhere in `src/`.

## Tests

Unit tests (`tests/`) use Jest (`jest-expo`) and [React Native Testing Library](https://oss.callstack.com/react-native-testing-library/): `bun run test`.

End-to-end tests (`e2e/`) use [Playwright](https://playwright.dev/) on the web version of the app, against the real server. With the stack running (`docker compose up -d`):

```bash
bunx playwright install chromium   # once
bun run test:e2e
```

They reuse the Expo server on `http://localhost:8081` (or start one) and create a new account on the server for each run. Set `E2E_API_URL` if the server is not on `http://localhost:8000`.
