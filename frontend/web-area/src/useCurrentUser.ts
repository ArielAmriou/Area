import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { client } from "./api";
import type { components } from "./schema";
import { clearToken, getToken } from "./session";

export type CurrentUser = components["schemas"]["UserRead"];

/**
 * The signed-in account, from GET /users/me. Sends the person to /login when there is no
 * valid session. Stays null while loading, or if the server can't be reached.
 */
export function useCurrentUser(): CurrentUser | null {
  const navigate = useNavigate();
  const [user, setUser] = useState<CurrentUser | null>(null);

  useEffect(() => {
    if (!getToken()) {
      navigate("/login", { replace: true });
      return;
    }
    let ignore = false;
    client
      .GET("/users/me")
      .then(({ data, response }) => {
        if (ignore) return;
        if (response.status === 401) {
          clearToken();
          navigate("/login", { replace: true });
        } else if (data) {
          setUser(data);
        }
      })
      .catch(() => {
        // Server unreachable: keep the page, the avatar shows a placeholder.
      });
    return () => {
      ignore = true;
    };
  }, [navigate]);

  return user;
}

/** "camille.martin@…" → "CM". */
export function initialsOf(email: string): string {
  const parts = email.split("@")[0].split(/[._-]+/).filter(Boolean);
  return parts
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}
