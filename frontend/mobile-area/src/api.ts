import Constants from "expo-constants";

const metroHost = Constants.expoConfig?.hostUri?.split(":")[0] ?? "localhost";

export const API_URL: string = process.env.EXPO_PUBLIC_API_URL ?? `http://${metroHost}:8000`;

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    throw new Error(`${init?.method ?? "GET"} ${path} failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export type Health = { status: string; database: string };

export const getHealth = () => apiFetch<Health>("/health");
