import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'

export function useCompany() {
  const [company, setCompany] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    async function loadCompany() {
      try {
        const { data: { user }, error: userError } =
          await supabase.auth.getUser()

        if (userError) throw userError
        if (!user) throw new Error('المستخدم غير مسجل الدخول')

        const { data, error } = await supabase
          .from('company_members')
          .select('company_id, role, companies(id, name, business_type, logo_url)')
          .eq('user_id', user.id)
          .limit(1)
          .maybeSingle()

        if (error) throw error

        if (!data?.companies) {
          throw new Error('لم يتم العثور على نشاط مرتبط بحسابك')
        }

        setCompany({
          ...data.companies,
          role: data.role,
          company_id: data.company_id,
        })
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadCompany()
  }, [])

  return { company, loading, error }
}