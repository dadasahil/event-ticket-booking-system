import { apiRequest } from './api.js'

export function registerAccount(details) {
  return apiRequest('/auth/register', { method: 'POST', body: details })
}

export function signIn(credentials) {
  return apiRequest('/auth/login', { method: 'POST', body: credentials })
}

export function signInWithGoogle(credential) {
  return apiRequest('/auth/google', { method: 'POST', body: { credential } })
}

export function getCurrentUser() {
  return apiRequest('/auth/me')
}
