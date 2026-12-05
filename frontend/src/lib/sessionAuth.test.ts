import { afterEach, expect, test } from 'vitest'
import { clearSessionAuth, sessionAuthHeaders, setSessionAuth } from './sessionAuth'

afterEach(clearSessionAuth)

test('starts without credentials', () => {
  clearSessionAuth()
  expect(sessionAuthHeaders()).toEqual({})
})

test('basic auth is added to requests in memory only', () => {
  setSessionAuth('developer', 'super-secret-password')
  expect(sessionAuthHeaders().Authorization).toBe(`Basic ${btoa('developer:super-secret-password')}`)
})

test('clearing credentials removes the header', () => {
  setSessionAuth('developer', 'super-secret-password')
  clearSessionAuth()
  expect(sessionAuthHeaders()).toEqual({})
})
