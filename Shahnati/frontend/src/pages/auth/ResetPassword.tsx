import { useState } from 'react'
import { ArrowLeft, Eye, EyeOff, LockKeyhole, ShieldCheck, Truck } from 'lucide-react'
import { supabase } from '../../lib/supabase'
import '../../App.css'

type ResetPasswordProps = { onComplete: () => void }
export default function ResetPassword({ onComplete }: ResetPasswordProps) {
  const [password,setPassword]=useState(''); const [confirmPassword,setConfirmPassword]=useState('')
  const [showPassword,setShowPassword]=useState(false); const [showConfirm,setShowConfirm]=useState(false)
  const [message,setMessage]=useState(''); const [isLoading,setIsLoading]=useState(false)
  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage('')
    if(password.length<6){setMessage('كلمة المرور يجب أن تتكون من 6 أحرف على الأقل.');return}
    if(password!==confirmPassword){setMessage('كلمتا المرور غير متطابقتين.');return}
    try { setIsLoading(true); const {error}=await supabase.auth.updateUser({password})
      if(error){setMessage(error.code==='weak_password'?'كلمة المرور ضعيفة. اختر كلمة مرور أقوى.':'تعذر تحديث كلمة المرور. افتح أحدث رابط وصل إلى بريدك وحاول مجدداً.');return}
      setMessage('تم تحديث كلمة المرور بنجاح. يمكنك الآن تسجيل الدخول بكلمة المرور الجديدة.')
      await supabase.auth.signOut({scope:'local'}); onComplete()
    } catch {setMessage('تعذر الاتصال بخدمة تحديث كلمة المرور.')} finally {setIsLoading(false)}
  }
  return <main className="login-page" dir="rtl">
    <section className="login-brand-panel"><div className="login-brand"><div className="login-brand-icon"><Truck size={27}/></div><div><strong>شحنتي</strong><span>SHAHNATI</span></div></div>
      <div className="login-brand-content"><span className="login-overline">حماية حسابك</span><h1>كلمة مرور جديدة،<br/><span>وبداية آمنة.</span></h1><p>اختر كلمة مرور جديدة لحسابك، واحرص على عدم مشاركتها مع أي شخص.</p><div className="login-feature"><div><ShieldCheck size={21}/></div><span><strong>حسابك في أمان</strong><small>لا تشارك رابط الاستعادة مع الآخرين</small></span></div></div>
      <div className="login-brand-footer">© 2026 SHAHNATI · جميع الحقوق محفوظة</div></section>
    <section className="login-form-panel"><div className="login-form-container"><div className="login-mobile-brand"><div className="login-brand-icon"><Truck size={24}/></div><strong>شحنتي</strong></div>
      <div className="login-heading"><span>استعادة الحساب</span><h2>تعيين كلمة مرور جديدة</h2><p>أدخل كلمة المرور الجديدة وأعد إدخالها للتأكيد.</p></div>
      <form className="login-form" onSubmit={handleSubmit}>
        <label className="login-field"><span>كلمة المرور الجديدة</span><div className="login-input-wrap"><LockKeyhole size={18}/><input type={showPassword?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} placeholder="6 أحرف على الأقل" autoComplete="new-password" required minLength={6}/><button type="button" className="password-toggle" onClick={()=>setShowPassword(!showPassword)} aria-label="إظهار أو إخفاء كلمة المرور">{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></label>
        <label className="login-field"><span>تأكيد كلمة المرور</span><div className="login-input-wrap"><LockKeyhole size={18}/><input type={showConfirm?'text':'password'} value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)} placeholder="أعد إدخال كلمة المرور" autoComplete="new-password" required minLength={6}/><button type="button" className="password-toggle" onClick={()=>setShowConfirm(!showConfirm)} aria-label="إظهار أو إخفاء تأكيد كلمة المرور">{showConfirm?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></label>
        {message && <div className="register-message" role="status">{message}</div>}
        <button type="submit" className="login-submit" disabled={isLoading}>{isLoading?'جارٍ تحديث كلمة المرور...':'حفظ كلمة المرور'}{!isLoading&&<ArrowLeft size={18}/>}</button>
      </form><div className="login-security"><ShieldCheck size={16}/><span>بياناتك محمية ويتم التعامل معها بأمان</span></div>
    </div></section></main>
}
