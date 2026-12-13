import createClient from 'openapi-fetch'
import type { paths } from './schema'

export const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/**
 * Client typed from the server's OpenAPI file (regenerate with `bun run generate:api`).
 * The server keeps the session in an HttpOnly cookie: `credentials: 'include'` sends it.
 */
export const client = createClient<paths>({ baseUrl: API_URL, credentials: 'include' })

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    throw new Error(`${init?.method ?? 'GET'} ${path} failed: ${response.status}`)
  }
  return (await response.json()) as T
}

export type Health = { status: string; database: string }

export const getHealth = () => apiFetch<Health>('/health')
