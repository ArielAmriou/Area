import createClient from 'openapi-fetch'
import type { paths } from './schema'

export const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/**
 * Client typed from the server's OpenAPI file (regenerate with `bun run generate:api`).
 * The server keeps the session in an HttpOnly cookie: `credentials: 'include'` sends it.
 */
export const client = createClient<paths>({ baseUrl: API_URL, credentials: 'include' })
