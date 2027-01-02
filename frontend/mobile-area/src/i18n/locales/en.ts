// English texts of the mobile app: the reference language. Every other language has the same keys
// (see `fr.ts`, `es.ts`, `de.ts`, `it.ts`). Plurals use i18next's suffixes: `_one`, `_other`.
// https://www.i18next.com/translation-function/plurals

const en = {
  language: {
    // This language. Read with t(), so a component shows its dates again when the language changes.
    code: "en",
  },
  common: {
    tryAgain: "Try again",
    loading: "Loading",
    somethingWrong: "Something went wrong. Try again.",
  },
  date: {
    // "December 14, 2026". Written by hand: Hermes only partly supports Intl.DateTimeFormat.
    long: "{{month}} {{day}}, {{year}}",
    month0: "January",
    month1: "February",
    month2: "March",
    month3: "April",
    month4: "May",
    month5: "June",
    month6: "July",
    month7: "August",
    month8: "September",
    month9: "October",
    month10: "November",
    month11: "December",
  },
  tabs: {
    automations: "Automations",
    account: "Account",
  },
  field: {
    show: "Show",
    hide: "Hide",
  },
  login: {
    title: "Log in",
    server: "Server",
    edit: "Edit",
    done: "Done",
    google: "Continue with Google",
    or: "or",
    email: "Email",
    password: "Password",
    forgot: "Forgot?",
    enterBoth: "Enter your email and password.",
    wrongCredentials: "Incorrect email or password.",
    cantReach: "Can't reach the server. Check its address and try again.",
    loggingIn: "Logging in…",
    logIn: "Log in",
    noAccount: "No account?",
    createAccount: "Create an account",
  },
  workflows: {
    title: "My automations",
    loadError: "Can't load your automations. Check your connection and try again.",
    empty: "No automations yet.",
    useWeb: "To create or edit an automation, use the web version.",
    on: "On",
    off: "Off",
    // After "On" or "Off".
    updated: " · updated {{when}}",
    turnedOn: '"{{name}}" turned on.',
    turnedOff: '"{{name}}" turned off.',
    cantTurnOn: 'Couldn\'t turn on "{{name}}". Try again.',
    cantTurnOff: 'Couldn\'t turn off "{{name}}". Try again.',
    undo: "Undo",
  },
  profile: {
    title: "Account",
    memberSince: "Member since",
    role: "Role",
    admin: "Admin",
    member: "Member",
    server: "Server",
    loadError: "Can't load your account. Try again.",
    logOut: "Log out",
  },
};

export default en;

/** The shape every language follows: the same keys as English, with any text. */
type Texts<T> = { [K in keyof T]: T[K] extends string ? string : Texts<T[K]> };
export type Translation = Texts<typeof en>;
