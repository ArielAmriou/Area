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
