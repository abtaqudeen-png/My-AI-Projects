import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type JSX,
} from 'react';
import {
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  PlusCircle,
  RefreshCw,
  Search,
  ShieldCheck,
  UserRound,
  Wrench,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  TechnicianProfileForm,
  emptyTechnicianProfile,
} from '../components/TechnicianProfileForm';
import {
  ConfirmModal,
  EmptyState,
  ErrorBanner,
  Modal,
  Spinner,
  useToast,
} from '../components/ui';
import { api, errorMessage } from '../lib/api';
import { useAuth } from '../lib/auth';
import { availabilityLabels, formatDate, roleLabels } from '../lib/labels';
import type { Role, TechnicianProfileInput, User } from '../lib/types';

const roleTabs: { value: Role | ''; label: string }[] = [
  { value: '', label: 'الكل' },
  { value: 'customer', label: 'العملاء' },
  { value: 'technician', label: 'الفنيون' },
  { value: 'admin', label: 'المديرون' },
];

const roleIcons: Record<Role, JSX.Element> = {
  customer: <UserRound size={16} />,
  technician: <Wrench size={16} />,
  admin: <ShieldCheck size={16} />,
};

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const [users, setUsers] = useState<User[]>([]);
  const [roleFilter, setRoleFilter] = useState<Role | ''>('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [showCreate, setShowCreate] = useState(false);
  const [newRole, setNewRole] = useState<Role>('customer');
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [buildingNumber, setBuildingNumber] = useState('');
  const [apartmentNumber, setApartmentNumber] = useState('');
  const [createError, setCreateError] = useState('');
  const [creating, setCreating] = useState(false);

  const [createProfile, setCreateProfile] =
    useState<TechnicianProfileInput>(emptyTechnicianProfile);
  const [profileTarget, setProfileTarget] = useState<User | null>(null);
  const [editProfile, setEditProfile] =
    useState<TechnicianProfileInput>(emptyTechnicianProfile);
  const [profileError, setProfileError] = useState('');
  const [statusTarget, setStatusTarget] = useState<User | null>(null);
  const [passwordTarget, setPasswordTarget] = useState<User | null>(null);
  const [resetPassword, setResetPassword] = useState('');
  const [resetConfirm, setResetConfirm] = useState('');
  const [resetError, setResetError] = useState('');
  const [busy, setBusy] = useState(false);

  // Sequence guard: only the newest list request may update the table, so a
  // slow response for a previous role tab can never overwrite the current one.
  const loadSeqRef = useRef(0);

  const load = useCallback(async () => {
    const seq = ++loadSeqRef.current;
    setLoading(true);
    setError('');
    try {
      const data = await api.adminListUsers(roleFilter || undefined);
      if (seq !== loadSeqRef.current) return;
      setUsers(data);
    } catch (err) {
      if (seq !== loadSeqRef.current) return;
      setError(errorMessage(err));
    } finally {
      if (seq === loadSeqRef.current) setLoading(false);
    }
  }, [roleFilter]);

  const changeRoleFilter = (value: Role | '') => {
    if (value === roleFilter) return;
    // Clear the previous role's rows immediately so they are never shown
    // under the newly selected tab while the new list loads.
    setUsers([]);
    setError('');
    setRoleFilter(value);
  };

  useEffect(() => {
    void load();
  }, [load]);

  const visible = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return users;
    return users.filter((item) =>
      `${item.id} ${item.username} ${item.full_name}`.toLowerCase().includes(term),
    );
  }, [users, search]);

  const resetCreateForm = useCallback(() => {
    setNewRole('customer');
    setUsername('');
    setFullName('');
    setPassword('');
    setConfirmPassword('');
    setShowPassword(false);
    setBuildingNumber('');
    setApartmentNumber('');
    setCreateProfile(emptyTechnicianProfile);
    setCreateError('');
  }, []);

  const openCreate = () => {
    resetCreateForm();
    setShowCreate(true);
  };

  const closeCreate = () => {
    resetCreateForm();
    setShowCreate(false);
  };

  const submitCreate = async (event: FormEvent) => {
    event.preventDefault();
    setCreateError('');
    if (username.trim().length < 3 || username.trim().length > 50) {
      setCreateError('اسم المستخدم يجب أن يكون بين 3 و50 حرفًا.');
      return;
    }
    if (fullName.trim().length < 2 || fullName.trim().length > 150) {
      setCreateError('الاسم الكامل يجب أن يكون حرفين على الأقل.');
      return;
    }
    if (password.length < 12 || password.length > 128) {
      setCreateError('كلمة المرور يجب أن تكون 12 حرفًا على الأقل.');
      return;
    }
    if (password !== confirmPassword) {
      setCreateError('كلمتا المرور غير متطابقتين.');
      return;
    }
    if (
      newRole === 'customer' &&
      (!buildingNumber.trim() || !apartmentNumber.trim())
    ) {
      setCreateError('أدخل رقم المبنى ورقم الشقة للعميل؛ تُحفظ في حسابه وتُستخدم في طلباته.');
      return;
    }
    setCreating(true);
    try {
      const created = await api.adminCreateUser(newRole, {
        username: username.trim(),
        full_name: fullName.trim(),
        password,
        ...(newRole === 'customer'
          ? {
              building_number: buildingNumber.trim(),
              apartment_number: apartmentNumber.trim(),
            }
          : {}),
        ...(newRole === 'technician' ? { profile: createProfile } : {}),
      });
      toast(
        'success',
        `تم إنشاء حساب ${roleLabels[created.role]} «${created.full_name}» (${created.username}) بنجاح.`,
      );
      closeCreate();
      await load();
    } catch (err) {
      setCreateError(errorMessage(err));
    } finally {
      setCreating(false);
    }
  };

  const toggleStatus = async () => {
    if (!statusTarget) return;
    setBusy(true);
    try {
      const updated = await api.adminSetUserStatus(
        statusTarget.id,
        !statusTarget.is_active,
      );
      setUsers((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      );
      toast(
        'success',
        updated.is_active
          ? `تم تفعيل حساب «${updated.full_name}».`
          : `تم تعطيل حساب «${updated.full_name}».`,
      );
      setStatusTarget(null);
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const resetPasswordForm = useCallback(() => {
    setResetPassword('');
    setResetConfirm('');
    setResetError('');
  }, []);

  const openPasswordReset = (item: User) => {
    resetPasswordForm();
    setPasswordTarget(item);
  };

  const closePasswordReset = () => {
    resetPasswordForm();
    setPasswordTarget(null);
  };

  const submitReset = async (event: FormEvent) => {
    event.preventDefault();
    if (!passwordTarget) return;
    setResetError('');
    if (resetPassword.length < 12 || resetPassword.length > 128) {
      setResetError('كلمة المرور الجديدة يجب أن تكون 12 حرفًا على الأقل.');
      return;
    }
    if (resetPassword !== resetConfirm) {
      setResetError('كلمتا المرور غير متطابقتين.');
      return;
    }
    setBusy(true);
    try {
      await api.adminResetPassword(passwordTarget.id, resetPassword);
      toast(
        'success',
        `تمت إعادة تعيين كلمة مرور «${passwordTarget.full_name}». سلّمها له بطريقة آمنة.`,
      );
      closePasswordReset();
    } catch (err) {
      setResetError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const openProfile = (item: User) => {
    setProfileError('');
    setEditProfile({
      specialties: item.specialties ?? [],
      zones: item.zones ?? [],
      work_days: item.work_days ?? [],
      work_start: item.work_start,
      work_end: item.work_end,
      availability: item.availability ?? 'available',
      max_open_tickets: item.max_open_tickets,
    });
    setProfileTarget(item);
  };

  const submitProfile = async (event: FormEvent) => {
    event.preventDefault();
    if (!profileTarget) return;
    setProfileError('');
    setBusy(true);
    try {
      const updated = await api.adminUpdateTechnicianProfile(
        profileTarget.id,
        editProfile,
      );
      setUsers((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      );
      toast('success', `تم تحديث ملف الفني «${updated.full_name}».`);
      setProfileTarget(null);
    } catch (err) {
      setProfileError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHead
        title="إدارة المستخدمين"
        subtitle="إنشاء حسابات العملاء والفنيين والمديرين، وتفعيلها أو تعطيلها، وإعادة تعيين كلمات المرور."
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => void load()}>
              <RefreshCw size={16} /> تحديث
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={openCreate}
            >
              <PlusCircle size={17} /> مستخدم جديد
            </button>
          </>
        }
      />

      <div className="filter-bar card">
        <div className="segmented" role="group" aria-label="تصفية حسب الدور">
          {roleTabs.map((tab) => (
            <button
              key={tab.label}
              type="button"
              className={roleFilter === tab.value ? 'active' : ''}
              onClick={() => changeRoleFilter(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <label className="search-box">
          <Search size={17} />
          <input
            type="search"
            value={search}
            placeholder="ابحث بالاسم أو اسم المستخدم…"
            onChange={(event) => setSearch(event.target.value)}
            aria-label="بحث في المستخدمين"
          />
        </label>
      </div>

      {loading ? (
        <Spinner label="جارٍ تحميل المستخدمين…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={() => void load()} />
      ) : visible.length === 0 ? (
        <EmptyState
          title="لا يوجد مستخدمون مطابقون"
          hint="أنشئ مستخدمًا جديدًا من زر «مستخدم جديد»."
        />
      ) : (
        <section className="card">
          <p className="result-count">عدد المستخدمين المعروضين: {visible.length}</p>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>المستخدم</th>
                  <th>الدور</th>
                  <th>الحالة</th>
                  <th>تاريخ الإنشاء</th>
                  <th>إجراءات</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((item) => (
                  <tr key={item.id}>
                    <td data-label="المستخدم">
                      <strong>{item.full_name}</strong>
                      <small className="cell-sub">
                        اسم المستخدم: {item.username} · #{item.id}
                        {currentUser?.id === item.id ? ' · حسابك' : ''}
                        {item.role === 'customer'
                          ? ` · مبنى ${item.building_number ?? '—'} · شقة ${item.apartment_number ?? '—'}`
                          : ''}
                        {item.role === 'technician'
                          ? ` · ${availabilityLabels[item.availability ?? 'available']} · ${
                              item.specialties?.length
                                ? item.specialties.join('، ')
                                : 'فني عام'
                            }${
                              item.zones?.length
                                ? ` · يغطي: ${item.zones.join('، ')}`
                                : ''
                            }`
                          : ''}
                      </small>
                    </td>
                    <td data-label="الدور">
                      <span className="role-chip">
                        {roleIcons[item.role]} {roleLabels[item.role]}
                      </span>
                    </td>
                    <td data-label="الحالة">
                      <span
                        className={`badge ${item.is_active ? 'badge-active' : 'badge-inactive'}`}
                      >
                        {item.is_active ? 'نشط' : 'معطّل'}
                      </span>
                    </td>
                    <td data-label="تاريخ الإنشاء">{formatDate(item.created_at)}</td>
                    <td data-label="إجراءات">
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          disabled={currentUser?.id === item.id && item.is_active}
                          title={
                            currentUser?.id === item.id
                              ? 'لا يمكنك تعطيل حسابك الخاص'
                              : undefined
                          }
                          onClick={() => setStatusTarget(item)}
                        >
                          {item.is_active ? 'تعطيل' : 'تفعيل'}
                        </button>
                        {item.role === 'technician' ? (
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => openProfile(item)}
                          >
                            <Wrench size={15} /> التخصص والجدول
                          </button>
                        ) : null}
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => openPasswordReset(item)}
                        >
                          <KeyRound size={15} /> كلمة المرور
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {showCreate ? (
        <Modal title="إنشاء مستخدم جديد" onClose={closeCreate}>
          <form onSubmit={submitCreate} noValidate autoComplete="off">
            <fieldset className="role-fieldset">
              <legend>نوع الحساب *</legend>
              <div className="segmented segmented-wide" role="group" aria-label="نوع الحساب">
                {(Object.keys(roleLabels) as Role[]).map((role) => (
                  <button
                    key={role}
                    type="button"
                    className={newRole === role ? 'active' : ''}
                    onClick={() => setNewRole(role)}
                    disabled={creating}
                  >
                    {roleLabels[role]}
                  </button>
                ))}
              </div>
            </fieldset>
            <label className="field">
              <span>الاسم الكامل *</span>
              <input
                type="text"
                name="new-user-full-name"
                autoComplete="off"
                value={fullName}
                maxLength={150}
                placeholder="مثال: محمد أحمد"
                onChange={(event) => setFullName(event.target.value)}
                disabled={creating}
                autoFocus
              />
            </label>
            <label className="field">
              <span>اسم المستخدم *</span>
              <input
                type="text"
                name="new-user-username"
                autoComplete="off"
                value={username}
                maxLength={50}
                placeholder="اسم دخول فريد (3 أحرف على الأقل)"
                onChange={(event) => setUsername(event.target.value)}
                disabled={creating}
              />
            </label>
            <label className="field">
              <span>كلمة المرور * (12 حرفًا على الأقل)</span>
              <span className="password-wrap">
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="new-user-password"
                  value={password}
                  maxLength={128}
                  autoComplete="new-password"
                  onChange={(event) => setPassword(event.target.value)}
                  disabled={creating}
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={showPassword ? 'إخفاء كلمة المرور' : 'إظهار كلمة المرور'}
                  onClick={() => setShowPassword((value) => !value)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </span>
            </label>
            <label className="field">
              <span>تأكيد كلمة المرور *</span>
              <input
                type={showPassword ? 'text' : 'password'}
                name="new-user-password-confirm"
                value={confirmPassword}
                maxLength={128}
                autoComplete="new-password"
                onChange={(event) => setConfirmPassword(event.target.value)}
                disabled={creating}
              />
            </label>
            {newRole === 'customer' ? (
              <div className="form-grid">
                <label className="field">
                  <span>رقم المبنى *</span>
                  <input
                    type="text"
                    name="new-customer-building"
                    autoComplete="off"
                    value={buildingNumber}
                    maxLength={50}
                    placeholder="مثال: 12"
                    onChange={(event) => setBuildingNumber(event.target.value)}
                    disabled={creating}
                  />
                </label>
                <label className="field">
                  <span>رقم الشقة *</span>
                  <input
                    type="text"
                    name="new-customer-apartment"
                    autoComplete="off"
                    value={apartmentNumber}
                    maxLength={50}
                    placeholder="مثال: 304"
                    onChange={(event) => setApartmentNumber(event.target.value)}
                    disabled={creating}
                  />
                </label>
              </div>
            ) : null}
            {newRole === 'technician' ? (
              <TechnicianProfileForm
                value={createProfile}
                onChange={setCreateProfile}
                disabled={creating}
              />
            ) : null}
            {createError ? (
              <div className="error-banner" role="alert">
                {createError}
              </div>
            ) : null}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={closeCreate}
                disabled={creating}
              >
                تراجع
              </button>
              <button type="submit" className="btn btn-primary" disabled={creating}>
                {creating ? <Loader2 className="spin" size={17} /> : null}
                إنشاء الحساب
              </button>
            </div>
          </form>
        </Modal>
      ) : null}

      {statusTarget ? (
        <ConfirmModal
          key={statusTarget.id}
          title={statusTarget.is_active ? 'تعطيل الحساب' : 'تفعيل الحساب'}
          description={
            statusTarget.is_active
              ? `سيُمنع «${statusTarget.full_name}» من تسجيل الدخول فورًا.${
                  statusTarget.role === 'technician'
                    ? ' وستُعاد إسناد بلاغاته المفتوحة إلى فنيين آخرين إن توفروا.'
                    : ''
                }`
              : `سيتمكن «${statusTarget.full_name}» من تسجيل الدخول مجددًا.${
                  statusTarget.role === 'technician'
                    ? ' وقد تُسند إليه البلاغات المنتظرة تلقائيًا.'
                    : ''
                }`
          }
          submitLabel={statusTarget.is_active ? 'نعم، تعطيل الحساب' : 'نعم، تفعيل الحساب'}
          danger={statusTarget.is_active}
          busy={busy}
          onCancel={() => setStatusTarget(null)}
          onConfirm={() => void toggleStatus()}
        />
      ) : null}

      {profileTarget ? (
        <Modal
          key={profileTarget.id}
          title={`تخصص وجدول الفني ${profileTarget.full_name}`}
          onClose={() => setProfileTarget(null)}
        >
          <form onSubmit={submitProfile} noValidate autoComplete="off">
            <TechnicianProfileForm
              value={editProfile}
              onChange={setEditProfile}
              disabled={busy}
            />
            {profileError ? (
              <div className="error-banner" role="alert">
                {profileError}
              </div>
            ) : null}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setProfileTarget(null)}
                disabled={busy}
              >
                تراجع
              </button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? <Loader2 className="spin" size={17} /> : null}
                حفظ الملف
              </button>
            </div>
          </form>
        </Modal>
      ) : null}

      {passwordTarget ? (
        <Modal
          key={passwordTarget.id}
          title={`إعادة تعيين كلمة مرور ${passwordTarget.full_name}`}
          onClose={closePasswordReset}
        >
          <form onSubmit={submitReset} noValidate autoComplete="off">
            <p className="modal-desc">
              عيّن كلمة مرور جديدة (12 حرفًا على الأقل) وسلّمها للمستخدم بطريقة
              آمنة.
            </p>
            <label className="field">
              <span>كلمة المرور الجديدة *</span>
              <input
                type="password"
                name={`reset-password-${passwordTarget.id}`}
                value={resetPassword}
                maxLength={128}
                autoComplete="new-password"
                onChange={(event) => setResetPassword(event.target.value)}
                disabled={busy}
                autoFocus
              />
            </label>
            <label className="field">
              <span>تأكيد كلمة المرور الجديدة *</span>
              <input
                type="password"
                name={`reset-password-confirm-${passwordTarget.id}`}
                value={resetConfirm}
                maxLength={128}
                autoComplete="new-password"
                onChange={(event) => setResetConfirm(event.target.value)}
                disabled={busy}
              />
            </label>
            {resetError ? (
              <div className="error-banner" role="alert">
                {resetError}
              </div>
            ) : null}
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={closePasswordReset}
                disabled={busy}
              >
                تراجع
              </button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? <Loader2 className="spin" size={17} /> : null}
                حفظ كلمة المرور الجديدة
              </button>
            </div>
          </form>
        </Modal>
      ) : null}
    </>
  );
}
