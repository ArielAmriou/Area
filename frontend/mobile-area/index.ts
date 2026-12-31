// App entry: the polyfills must run before any app code, i18n uses them.
import "./src/polyfills";
// The texts, before the first screen.
import "./src/i18n";
import "expo-router/entry";
