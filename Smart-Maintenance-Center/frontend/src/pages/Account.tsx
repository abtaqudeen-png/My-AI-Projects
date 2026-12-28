import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  BellRing,
  KeyRound,
  LifeBuoy,
  Loader2,
  Save,
  ShieldAlert,
  UserRound,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import { ErrorBanner, SkeletonDetail, useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { homePathForRole, useAuth } from '../lib/auth';
import { roleLabels } from '../lib/labels';
import type { User } from '../lib/types';

type PreferenceKey =
  | 'notify_ticket_updates'
  | 'notify_comments'
  | 'notify_preventive';

const preferenceLabels: { key: PreferenceKey; label: string; hint: string }[] =
  [
    {
      key: 'notify_ticket_updates',
      label: 'تحديثات البلاغات',
      hint: 'إسناد البلاغ وقبوله وبدء العمل وإنهاؤه ومواعيد الوصول.',
    },
    {
      key: 'notify_comments',
      label: 'التعليقات والردود',
      hint: 'عندما يرد الفني أو الإدارة على أحد بلاغاتك.',
    },
    {
      key: 'notify_preventive',
      label: 'الزيارات الدورية',
      hint: 'تذكيرات زيارات الصيانة الدورية وتغيّرات مواعيدها.',
    },
  ];

export function AccountPage() {
  const { user, updateUser } = useAuth();
  const toast = useToast();
  const [profile, setProfile] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileError, setProfileError] = useState('');

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordBusy, setPasswordBusy] = useState(false);
  const [passwordError, setPasswordError] = useState('');

  const [prefBusy, setPrefBusy] = useState<PreferenceKey | null>(null);

  const load = async () => {
    setLoading(true);
    setLoadError('');
    try {
      const fresh = await api.me();
      setProfile(fresh);
      setFullName(fresh.full_name);
      setPhone(fresh.phone ?? '');
      updateUser(fresh);
    } catch (err) {
      setLoadError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
    // Load once on entry; updateUser only syncs the session copy.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!user) return null;
  const home = homePathForRole(user.role);

  const submitProfile = async (event: FormEvent) => {
    event.preventDefault();
    setProfileError('');
    if (fullName.trim().length < 2) {
      setProfileError('الاسم الكامل مطلوب (حرفان على الأقل).');
      return;
    }
    setProfileBusy(true);
    try {
      const updated = await api.updateProfile({
        full_name: fullName.trim(),
        phone: phone.trim() || null,
      });
      setProfile(updated);
      setFullName(updated.full_name);
      setPhone(updated.phone ?? '');
      updateUser(updated);
      toast('success', 'تم حفظ بيانات حسابك.');
    } catch (err) {
      setProfileError(errorMessage(err));
    } finally {
      setProfileBusy(false);
    }
  };

  const submitPassword = async (event: FormEvent) => {
    event.preventDefault();
    setPasswordError('');
    if (newPassword.length < 12) {
      setPasswordError('كلمة المرور الجديدة يجب أن تكون 12 حرفًا على الأقل.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('كلمة المرور الجديدة وتأكيدها غير متطابقين.');
      return;
    }
    setPasswordBusy(true);
    try {
      const result = await api.changePassword(currentPassword, newPassword);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      toast('success', result.message || 'تم تغيير كلمة المرور بنجاح.');
    } catch (err) {
      setPasswordError(errorMessage(err));
    } finally {
      setPasswordBusy(false);
    }
  };

  const togglePreference = async (key: PreferenceKey, value: boolean) => {
    if (!profile) return;
    setPrefBusy(key);
    try {
      const updated = await api.updateNotificationPreferences({
        [key]: value,
      });
      setProfile(updated);
      updateUser(updated);
      toast('success', 'تم حفظ تفضيلات الإشعارات.');
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setPrefBusy(null);
    }
  };

  return (
    <>
      <PageHead
        title="حسابي"
        subtitle="بياناتك الشخصية وكلمة المرور وتفضيلات الإشعارات والدعم."
      />

      {loading ? (
        <SkeletonDetail />
      ) : loadError || !profile ? (
        <ErrorBanner
          message={loadError || 'تعذّر تحميل بيانات الحساب.'}
          onRetry={() => void load()}
        />
      ) : (
        <div className="account-grid">
          <form className="card form-card" onSubmit={submitProfile} noValidate>
            <h2 className="section-title">
              <UserRound size={19} /> البيانات الشخصية
            </h2>
            <label className="field">
              <span>الاسم الكامل *</span>
              <input
                value={fullName}
                maxLength={150}
                disabled={profileBusy}
                onChange={(event) => setFullName(event.target.value)}
              />
            </label>
            <label className="field">
              <span>رقم الهاتف</span>
              <input
                value={phone}
                maxLength={20}
                inputMode="tel"
                dir="ltr"
                className="input-ltr"
                placeholder="+9665xxxxxxxx"
                disabled={profileBusy}
                onChange={(event) => setPhone(event.target.value)}
              />
              <small className="field-hint">
                يُستخدم للتواصل بشأن بلاغاتك عند الحاجة. اتركه فارغًا لحذفه.
              </small>
            </label>
            <div className="form-grid">
              <label className="field">
                <span>اسم المستخدم</span>
                <input value={profile.username} readOnly disabled />
              </label>
              <label className="field">
                <span>نوع الحساب</span>
                <input value={roleLabels[profile.role]} readOnly disabled />
              </label>
              <label className="field">
                <span>المبنى</span>
                <input
                  value={profile.building_number ?? 'غير مسجل'}
                  readOnly
                  disabled
                />
              </label>
              <label className="field">
                <span>الشقة</span>
                <input
                  value={profile.apartment_number ?? 'غير مسجلة'}
                  readOnly
                  disabled
                />
              </label>
            </div>
            <p className="muted-note">
              رقم المبنى والشقة تسجّلهما الإدارة في حسابك ولا يمكن تعديلهما
              من هنا؛ إن كانا غير صحيحين تواصل مع الإدارة عبر تعليقات أحد
              بلاغاتك أو أنشئ بلاغًا جديدًا.
            </p>
            {profileError ? (
              <div className="error-banner" role="alert">
                {profileError}
              </div>
            ) : null}
            <div className="form-actions">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={profileBusy}
              >
                {profileBusy ? (
                  <Loader2 className="spin" size={17} />
                ) : (
                  <Save size={17} />
                )}
                حفظ البيانات
              </button>
            </div>
          </form>

          <form className="card form-card" onSubmit={submitPassword} noValidate>
            <h2 className="section-title">
              <KeyRound size={19} /> تغيير كلمة المرور
            </h2>
            <label className="field">
              <span>كلمة المرور الحالية *</span>
              <input
                type="password"
                value={currentPassword}
                autoComplete="current-password"
                disabled={passwordBusy}
                onChange={(event) => setCurrentPassword(event.target.value)}
              />
            </label>
            <label className="field">
              <span>كلمة المرور الجديدة *</span>
              <input
                type="password"
                value={newPassword}
                autoComplete="new-password"
                disabled={passwordBusy}
                onChange={(event) => setNewPassword(event.target.value)}
              />
              <small className="field-hint">
                12 حرفًا على الأقل. اختر كلمة لا تستخدمها في حسابات أخرى.
              </small>
            </label>
            <label className="field">
              <span>تأكيد كلمة المرور الجديدة *</span>
              <input
                type="password"
                value={confirmPassword}
                autoComplete="new-password"
                disabled={passwordBusy}
                onChange={(event) => setConfirmPassword(event.target.value)}
              />
            </label>
            {passwordError ? (
              <div className="error-banner" role="alert">
                {passwordError}
              </div>
            ) : null}
            <div className="form-actions">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={
                  passwordBusy ||
                  !currentPassword ||
                  !newPassword ||
                  !confirmPassword
                }
              >
                {passwordBusy ? <Loader2 className="spin" size={17} /> : null}
                تغيير كلمة المرور
              </button>
            </div>
          </form>

          <section className="card form-card" aria-label="تفضيلات الإشعارات">
            <h2 className="section-title">
              <BellRing size={19} /> تفضيلات الإشعارات
            </h2>
            <ul className="preference-list">
              {preferenceLabels.map((item) => (
                <li key={item.key}>
                  <span className="preference-text">
                    <strong>{item.label}</strong>
                    <small>{item.hint}</small>
                  </span>
                  <label className="switch">
                    <input
                      type="checkbox"
                      checked={profile[item.key]}
                      disabled={prefBusy !== null}
                      aria-label={item.label}
                      onChange={(event) =>
                        void togglePreference(item.key, event.target.checked)
                      }
                    />
                    <span className="switch-track" aria-hidden="true" />
                  </label>
                </li>
              ))}
            </ul>
            <p className="muted-note">
              إشعارات الحالات الحرجة والسلامة تصلك دائمًا حتى لو أوقفت هذه
              التفضيلات، لأنها تتعلق بسلامتك.
            </p>
          </section>

          <section className="card form-card" aria-label="الدعم والطوارئ">
            <h2 className="section-title">
              <LifeBuoy size={19} /> الدعم والطوارئ
            </h2>
            <div className="error-banner" role="note">
              <ShieldAlert size={19} />
              <span>
                عند خطر فوري (تسرب غاز، حريق، شرر أو صعق كهربائي): غادر
                المنطقة فورًا إلى مكان آمن، وأغلق مصدر الخطر فقط إن كان ذلك
                آمنًا تمامًا، ثم اتصل برقم الطوارئ الرسمي الموحد{' '}
                <strong dir="ltr">911</strong>. لا تنتظر رد البلاغ في حالات
                الخطر.
              </span>
            </div>
            <h3 className="faq-title">أسئلة شائعة</h3>
            <dl className="faq-list">
              <div>
                <dt>كيف أتواصل مع الإدارة أو الفني؟</dt>
                <dd>
                  افتح بلاغك واكتب في قسم التعليقات؛ يصل ردك إلى الفني
                  المسند والإدارة، وتصلك إشعارات بردودهم.
                </dd>
              </div>
              <div>
                <dt>كيف أعرف موعد زيارة الفني؟</dt>
                <dd>
                  يظهر موعد الوصول في صفحة البلاغ فور تحديده، ويصلك إشعار
                  به. ويمكنك اقتراح موعد مفضل عند إنشاء البلاغ أو طلب
                  تغييره من صفحة البلاغ.
                </dd>
              </div>
              <div>
                <dt>عادت المشكلة بعد إغلاق البلاغ، ماذا أفعل؟</dt>
                <dd>
                  يمكنك إعادة فتح البلاغ المكتمل خلال 14 يومًا من إنهائه من
                  صفحة البلاغ، أو إنشاء بلاغ جديد بعد ذلك.
                </dd>
              </div>
              <div>
                <dt>رقم المبنى أو الشقة في حسابي غير صحيح؟</dt>
                <dd>
                  هذه البيانات تسجلها الإدارة؛ أخبرها عبر تعليقات بلاغك
                  لتصحيحها.
                </dd>
              </div>
            </dl>
            {user.role === 'customer' ? (
              <div className="form-actions">
                <Link to={`${home}/tickets/new`} className="btn btn-secondary">
                  إنشاء بلاغ جديد
                </Link>
                <Link to={`${home}/tickets`} className="btn btn-ghost">
                  بلاغاتي
                </Link>
              </div>
            ) : null}
          </section>
        </div>
      )}
    </>
  );
}
