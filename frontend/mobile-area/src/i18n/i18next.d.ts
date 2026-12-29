// Types the keys of t(): a key that doesn't exist in English is a type error.
// https://www.i18next.com/overview/typescript
import "i18next";
import type en from "./locales/en";

declare module "i18next" {
  interface CustomTypeOptions {
    defaultNS: "translation";
    resources: { translation: typeof en };
  }
}
