// Intl APIs that Hermes lacks or only partly supports, needed by Intl.RelativeTimeFormat
// ("5 minutes ago"). Each polyfill only installs itself when the engine needs it.
// The order matters: https://formatjs.github.io/docs/guides/react-native-hermes
import "@formatjs/intl-getcanonicallocales/polyfill.js";
import "@formatjs/intl-locale/polyfill.js";
import "@formatjs/intl-pluralrules/polyfill.js";
import "@formatjs/intl-pluralrules/locale-data/en.js";
import "@formatjs/intl-numberformat/polyfill.js";
import "@formatjs/intl-numberformat/locale-data/en.js";
import "@formatjs/intl-relativetimeformat/polyfill.js";
import "@formatjs/intl-relativetimeformat/locale-data/en.js";
