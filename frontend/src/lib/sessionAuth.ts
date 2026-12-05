/** The demo access password stays in memory; never stored in browser storage. */
let authorization: string | null = null

export function setSessionAuth(username: string, password: string): void {
  const value = new TextEncoder().encode(`${username}:${password}`)
  let binary = ''
  value.forEach(byte => { binary += String.fromCharCode(byte) })
  authorization = `Basic ${btoa(binary)}`
}

export function sessionAuthHeaders(): Record<string, string> {
  return authorization ? { Authorization: authorization } : {}
}

export function clearSessionAuth(): void { authorization = null }
