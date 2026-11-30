
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import type { Session } from '@supabase/supabase-js'
import { Link } from 'react-router-dom'
import { supabase } from '../../lib/supabase'

type AdminGuardProps = {
  session: Session | null
  authReady: boolean
  children: ReactNode
}

type CheckStatus = 'checking' | 'allowed' | 'denied'

export default function AdminGuard({
  session,
  authReady,
  children,
}: AdminGuardProps) {
  const [status, setStatus] = useState<CheckStatus>('checking')

  useEffect(() => {
    let cancelled = false

    async function verifyAdmin() {
      if (!authReady) return

      if (!session) {
        setStatus('denied')
        return
      }

      setStatus('checking')

      const { data, error } = await supabase.rpc('is_super_admin')

      if (cancelled) return

      setStatus(!error && data === true ? 'allowed' : 'denied')
    }

    void verifyAdmin()

    return () => {
      cancelled = true
    }
  }, [session?.user.id, authReady, session])

  if (!authReady || status === 'checking') {
    return (
      <div className="admin-check-screen" dir="rtl">
        جارٍ التحقق من صلاحيات مدير المنصة...
      </div>
    )
  }

  if (status === 'denied') {
    return (
      <div className="admin-check-screen" dir="rtl">
        <h2>غير مصرح بالدخول</h2>
        <p>يجب تسجيل الدخول بحساب يملك صلاحية مدير المنصة.</p>
        <Link to="/admin/login">العودة إلى دخول الإدارة</Link>
      </div>
    )
  }

  return <>{children}</>
}
