import { useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";

import { API_URL, getHealth } from "@/api";

export default function Index() {
  const [backend, setBackend] = useState("checking...");

  useEffect(() => {
    getHealth()
      .then((health) => setBackend(`${health.status} (database: ${health.database})`))
      .catch(() => setBackend("unreachable"));
  }, []);

  return (
    <View style={styles.container}>
      <Text>AREA</Text>
      <Text>
        Backend ({API_URL}): {backend}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
  },
});
