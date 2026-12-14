import { Redirect } from "expo-router";
import { useEffect, useState } from "react";

import { getToken } from "@/api/token";

/** Opens the automations screen when a token is stored, the login screen otherwise. */
export default function Index() {
  const [signedIn, setSignedIn] = useState<boolean | null>(null);

  useEffect(() => {
    getToken()
      .then((token) => setSignedIn(token !== null))
      .catch(() => setSignedIn(false));
  }, []);

  if (signedIn === null) return null;
  return <Redirect href={signedIn ? "/workflows" : "/login"} />;
}
