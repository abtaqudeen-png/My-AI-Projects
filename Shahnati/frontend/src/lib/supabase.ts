import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabasePublishableKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
if (!supabaseUrl || !supabasePublishableKey) throw new Error('Supabase environment variables are missing.')

let rememberSession = true
const authStorage = {
  getItem(key: string) { return window.localStorage.getItem(key) ?? window.sessionStorage.getItem(key) },
  setItem(key: string, value: string) {
    const target = rememberSession ? window.localStorage : window.sessionStorage
    const other = rememberSession ? window.sessionStorage : window.localStorage
    target.setItem(key, value); other.removeItem(key)
  },
  removeItem(key: string) { window.localStorage.removeItem(key); window.sessionStorage.removeItem(key) },
}
export function setRememberSession(remember: boolean) { rememberSession = remember }
export const supabase = createClient(supabaseUrl, supabasePublishableKey, { auth: { storage: authStorage, persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } })
export async function testSupabaseConnection() { const { error } = await supabase.auth.getSession(); if (error) throw error; return true }
