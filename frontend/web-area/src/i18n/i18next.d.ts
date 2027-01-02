// Types the keys of t() and <Trans> from the English texts.
// https://www.i18next.com/overview/typescript
import "i18next";
import type en from "./locales/en";

declare module "i18next" {
  interface CustomTypeOptions {
    defaultNS: "translation";
    resources: { translation: typeof en };
  }
}
