// Keeps the access token in a cookie set by the web client.
// Temporary: the server will set an httpOnly cookie itself later, and this file will go.
// A cookie set from JavaScript is still readable by JavaScript, so it is no safer than
// localStorage against XSS; it only gives an expiry and SameSite for free.

const COOKIE_NAME = "area_token";

/** Seconds left before the JWT's `exp` claim, or null if it has none. */
function secondsLeft(token: string): number | null {
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const { exp } = JSON.parse(atob(payload)) as { exp?: number };
    return typeof exp === "number" ? Math.max(0, exp - Math.floor(Date.now() / 1000)) : null;
  } catch {
    return null;
  }
}

function writeCookie(value: string, maxAge: number | null) {
  const parts = [`${COOKIE_NAME}=${encodeURIComponent(value)}`, "Path=/", "SameSite=Strict"];
  if (maxAge !== null) parts.push(`Max-Age=${maxAge}`);
  if (window.isSecureContext) parts.push("Secure");
  document.cookie = parts.join("; ");
}

export function saveToken(token: string) {
  writeCookie(token, secondsLeft(token));
}

export function getToken(): string | null {
  const entry = document.cookie.split("; ").find((part) => part.startsWith(`${COOKIE_NAME}=`));
  return entry ? decodeURIComponent(entry.slice(COOKIE_NAME.length + 1)) : null;
}

export function clearToken() {
  writeCookie("", 0);
}
