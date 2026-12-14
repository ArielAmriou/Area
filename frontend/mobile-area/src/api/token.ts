import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const TOKEN_KEY = "area.access-token";

// expo-secure-store has no web implementation: in the browser the token only lives in memory.
const persisted = Platform.OS !== "web";
let memoryToken: string | null = null;

export async function getToken(): Promise<string | null> {
  return persisted ? SecureStore.getItemAsync(TOKEN_KEY) : memoryToken;
}

export async function setToken(token: string): Promise<void> {
  if (persisted) {
    await SecureStore.setItemAsync(TOKEN_KEY, token);
  } else {
    memoryToken = token;
  }
}

export async function deleteToken(): Promise<void> {
  if (persisted) {
    await SecureStore.deleteItemAsync(TOKEN_KEY);
  } else {
    memoryToken = null;
  }
}
