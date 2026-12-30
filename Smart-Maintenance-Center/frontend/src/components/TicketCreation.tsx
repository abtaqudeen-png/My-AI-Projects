import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
} from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Bot,
  CalendarClock,
  CheckCircle2,
  ImagePlus,
  Loader2,
  PencilLine,
  X,
} from 'lucide-react';
import { Modal, useToast } from './ui';
import { api, errorMessage } from '../lib/api';
import {
  formatDateTime,
  ticketStatusLabels,
  toLocalInputValue,
} from '../lib/labels';
import type { DuplicateTicket, Ticket, TicketAnalysis } from '../lib/types';

/**
 * Shared final step of both intake paths (direct + guided conversation):
 * optional preferred visit time, up to 5 photos uploaded automatically
 * after the ticket is created, and an advisory duplicate warning before
 * the final submit. The review summary itself stays in TicketSummary;
 * classification and safety handling remain server-side rules.
 */

export const MAX_CREATION_PHOTOS = 5;
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;

interface PhotoItem {
  id: number;
  file: File;
  url: string;
}

type UploadStatus = 'waiting' | 'uploading' | 'done' | 'failed';

interface UploadItem {
  photoId: number;
  name: string;
  status: UploadStatus;
  error: string;
}

export type CreationPhase =
  | 'idle'
  | 'checking'
  | 'creating'
  | 'uploading'
  | 'partial';

export interface TicketCreation {
  photos: PhotoItem[];
  photoError: string;
  addPhotos: (files: FileList | null) => void;
  removePhoto: (id: number) => void;
  preferredAt: string;
  setPreferredAt: (value: string) => void;
  preferredNote: string;
  setPreferredNote: (value: string) => void;
  phase: CreationPhase;
  busy: boolean;
  duplicates: DuplicateTicket[] | null;
  uploads: UploadItem[];
  createdTicket: Ticket | null;
  error: string;
  submit: (summary: TicketAnalysis) => Promise<void>;
  proceedDespiteDuplicates: () => Promise<void>;
  cancelDuplicates: () => void;
  retryFailedUploads: () => Promise<void>;
  goToCreatedTicket: () => void;
}

export function useTicketCreation(): TicketCreation {
  const navigate = useNavigate();
  const toast = useToast();
  const [photos, setPhotos] = useState<PhotoItem[]>([]);
  const [photoError, setPhotoError] = useState('');
  const [preferredAt, setPreferredAt] = useState('');
  const [preferredNote, setPreferredNote] = useState('');
  const [phase, setPhase] = useState<CreationPhase>('idle');
  const [duplicates, setDuplicates] = useState<DuplicateTicket[] | null>(
    null,
  );
  const [uploads, setUploads] = useState<UploadItem[]>([]);
  const [createdTicket, setCreatedTicket] = useState<Ticket | null>(null);
  const [error, setError] = useState('');
  const nextPhotoId = useRef(1);
  const pendingSummary = useRef<TicketAnalysis | null>(null);
  const photosRef = useRef<PhotoItem[]>([]);
  photosRef.current = photos;

  useEffect(
    () => () => {
      for (const photo of photosRef.current) URL.revokeObjectURL(photo.url);
    },
    [],
  );

  const addPhotos = useCallback((files: FileList | null) => {
    if (!files || files.length === 0) return;
    const rejected: string[] = [];
    setPhotos((current) => {
      const next = [...current];
      for (const file of Array.from(files)) {
        if (next.length >= MAX_CREATION_PHOTOS) {
          rejected.push(
            `«${file.name}»: تجاوز الحد الأقصى (${MAX_CREATION_PHOTOS} صور).`,
          );
        } else if (!file.type.startsWith('image/')) {
          rejected.push(`«${file.name}»: الصور فقط عند إنشاء البلاغ.`);
        } else if (file.size > MAX_PHOTO_BYTES) {
          rejected.push(`«${file.name}»: أكبر من 5 ميغابايت.`);
        } else {
          next.push({
            id: nextPhotoId.current++,
            file,
            url: URL.createObjectURL(file),
          });
        }
      }
      return next;
    });
    setPhotoError(rejected.join(' '));
  }, []);

  const removePhoto = useCallback((id: number) => {
    setPhotos((current) => {
      const target = current.find((photo) => photo.id === id);
      if (target) URL.revokeObjectURL(target.url);
      return current.filter((photo) => photo.id !== id);
    });
    setPhotoError('');
  }, []);

  const uploadPhotos = useCallback(
    async (ticket: Ticket, items: PhotoItem[]): Promise<UploadItem[]> => {
      const state: UploadItem[] = items.map((photo) => ({
        photoId: photo.id,
        name: photo.file.name,
        status: 'waiting',
        error: '',
      }));
      setUploads([...state]);
      for (let index = 0; index < items.length; index += 1) {
        state[index] = { ...state[index], status: 'uploading' };
        setUploads([...state]);
        try {
          await api.uploadAttachment(ticket.id, items[index].file, 'before');
          state[index] = { ...state[index], status: 'done' };
        } catch (err) {
          state[index] = {
            ...state[index],
            status: 'failed',
            error: errorMessage(err),
          };
        }
        setUploads([...state]);
      }
      return state;
    },
    [],
  );

  const finish = useCallback(
    (ticket: Ticket, summary: TicketAnalysis) => {
      toast(
        'success',
        summary.is_emergency
          ? `تم إرسال طلبك رقم ${ticket.id} وصُعّد فورًا إلى الإدارة كحالة حرجة.`
          : ticket.technician_name
            ? `تم إنشاء الطلب رقم ${ticket.id} وإسناده إلى الفني ${ticket.technician_name}.`
            : `تم إنشاء الطلب رقم ${ticket.id} وهو بانتظار إسناد فني متاح.`,
      );
      navigate(`/customer/tickets/${ticket.id}`, { replace: true });
    },
    [navigate, toast],
  );

  const createAndUpload = useCallback(
    async (summary: TicketAnalysis) => {
      setPhase('creating');
      setError('');
      pendingSummary.current = summary;
      let ticket: Ticket;
      try {
        ticket = await api.createTicket({
          description: summary.description,
          confirmed: true,
          preferred_visit_at: preferredAt
            ? new Date(preferredAt).toISOString()
            : null,
          preferred_visit_note: preferredNote.trim() || null,
        });
      } catch (err) {
        setError(errorMessage(err));
        setPhase('idle');
        return;
      }
      // Read-back verification before any success message or photo
      // upload: on temporary per-instance storage a created ticket
      // can be invisible to the next request, and claiming success
      // then would be false. Photos are never uploaded to a ticket
      // we could not verify.
      try {
        const verified = await api.getTicket(ticket.id);
        if (
          verified.id !== ticket.id ||
          verified.description !== ticket.description ||
          verified.customer_id !== ticket.customer_id
        ) {
          throw new Error('verification mismatch');
        }
        ticket = verified;
      } catch {
        setCreatedTicket(ticket);
        setError(
          `أُنشئ البلاغ برقم ${ticket.id} لكن تعذّر التحقق من ظهوره؛ ` +
            'قد يكون الحفظ مؤقتًا تجريبيًا. راجع «بلاغاتي» قبل إعادة ' +
            'الإرسال حتى لا يتكرر البلاغ، ولم تُرفع أي صور بعد.',
        );
        setPhase('idle');
        return;
      }
      setCreatedTicket(ticket);
      const selected = photosRef.current;
      if (selected.length === 0) {
        finish(ticket, summary);
        return;
      }
      setPhase('uploading');
      const result = await uploadPhotos(ticket, selected);
      if (result.some((item) => item.status === 'failed')) {
        // The ticket exists and stays; only the failed photos need retry.
        setPhase('partial');
        return;
      }
      finish(ticket, summary);
    },
    [finish, preferredAt, preferredNote, uploadPhotos],
  );

  const submit = useCallback(
    async (summary: TicketAnalysis) => {
      if (phase !== 'idle') return;
      setError('');
      if (preferredAt) {
        const when = new Date(preferredAt);
        if (Number.isNaN(when.getTime()) || when.getTime() <= Date.now()) {
          setError('موعد الزيارة المفضل يجب أن يكون في المستقبل.');
          return;
        }
      }
      // Critical safety cases are never delayed by the advisory
      // duplicate warning; they were already escalated at analysis.
      if (summary.is_emergency) {
        await createAndUpload(summary);
        return;
      }
      setPhase('checking');
      let found: DuplicateTicket[] = [];
      try {
        const result = await api.duplicateCheck(
          summary.description,
          summary.maintenance_type,
        );
        found = result.duplicates;
      } catch {
        // Advisory only: a failed check must not block creating.
        found = [];
      }
      if (found.length > 0) {
        pendingSummary.current = summary;
        setDuplicates(found);
        setPhase('idle');
        return;
      }
      await createAndUpload(summary);
    },
    [createAndUpload, phase, preferredAt],
  );

  const proceedDespiteDuplicates = useCallback(async () => {
    const summary = pendingSummary.current;
    setDuplicates(null);
    pendingSummary.current = null;
    if (summary) await createAndUpload(summary);
  }, [createAndUpload]);

  const cancelDuplicates = useCallback(() => {
    setDuplicates(null);
    pendingSummary.current = null;
  }, []);

  const retryFailedUploads = useCallback(async () => {
    if (!createdTicket || phase !== 'partial') return;
    const failedIds = new Set(
      uploads
        .filter((item) => item.status === 'failed')
        .map((item) => item.photoId),
    );
    const retryItems = photosRef.current.filter((photo) =>
      failedIds.has(photo.id),
    );
    if (retryItems.length === 0) return;
    setPhase('uploading');
    const retried = await uploadPhotos(createdTicket, retryItems);
    const merged = uploads.map((item) => {
      const fresh = retried.find((entry) => entry.photoId === item.photoId);
      return fresh ?? item;
    });
    setUploads(merged);
    if (merged.some((item) => item.status === 'failed')) {
      setPhase('partial');
      return;
    }
    const summary = pendingSummary.current;
    finish(
      createdTicket,
      summary ?? ({ is_emergency: false } as TicketAnalysis),
    );
  }, [createdTicket, finish, phase, uploadPhotos, uploads]);

  const goToCreatedTicket = useCallback(() => {
    if (createdTicket) {
      navigate(`/customer/tickets/${createdTicket.id}`, { replace: true });
    }
  }, [createdTicket, navigate]);

  return {
    photos,
    photoError,
    addPhotos,
    removePhoto,
    preferredAt,
    setPreferredAt,
    preferredNote,
    setPreferredNote,
    phase,
    busy: phase === 'checking' || phase === 'creating' || phase === 'uploading',
    duplicates,
    uploads,
    createdTicket,
    error,
    submit,
    proceedDespiteDuplicates,
    cancelDuplicates,
    retryFailedUploads,
    goToCreatedTicket,
  };
}

/** Preferred-visit + photo fields shown inside the review summary. */
export function CreationExtras({
  creation,
  disabled,
}: {
  creation: TicketCreation;
  disabled: boolean;
}) {
  const onFiles = (event: ChangeEvent<HTMLInputElement>) => {
    creation.addPhotos(event.target.files);
    event.target.value = '';
  };
  return (
    <div className="creation-extras">
      <div className="form-grid">
        <label className="field">
          <span>
            <CalendarClock size={15} /> موعد زيارة مفضل (اختياري)
          </span>
          <input
            type="datetime-local"
            value={creation.preferredAt}
            min={toLocalInputValue(new Date())}
            disabled={disabled}
            onChange={(event) => creation.setPreferredAt(event.target.value)}
          />
          <small className="field-hint">
            سنحاول مراعاته، لكنه لا يغيّر أولوية البلاغ أو موعد الاستجابة.
          </small>
        </label>
        <label className="field">
          <span>ملاحظة عن الموعد (اختياري)</span>
          <input
            value={creation.preferredNote}
            maxLength={500}
            disabled={disabled}
            placeholder="مثال: بعد الساعة الخامسة مساءً"
            onChange={(event) => creation.setPreferredNote(event.target.value)}
          />
        </label>
      </div>

      <div className="field">
        <span>
          صور المشكلة (اختياري، حتى {MAX_CREATION_PHOTOS} صور، كل صورة حتى 5
          ميغابايت)
        </span>
        <label className="photo-add">
          <ImagePlus size={19} />
          إضافة صور
          <input
            type="file"
            accept="image/*"
            multiple
            className="sr-only"
            disabled={
              disabled || creation.photos.length >= MAX_CREATION_PHOTOS
            }
            onChange={onFiles}
          />
        </label>
        <small className="field-hint">
          تُرفع الصور تلقائيًا بعد إنشاء البلاغ والتحقق من ظهوره. إن فشل
          رفع صورة يمكنك إعادة المحاولة دون إعادة إنشاء البلاغ.
        </small>
        {creation.photos.length > 0 ? (
          <ul className="photo-grid">
            {creation.photos.map((photo) => (
              <li key={photo.id} className="photo-item">
                <img src={photo.url} alt={photo.file.name} />
                <span className="photo-name" title={photo.file.name}>
                  {photo.file.name}
                </span>
                <button
                  type="button"
                  className="photo-remove"
                  aria-label={`إزالة الصورة ${photo.file.name}`}
                  disabled={disabled}
                  onClick={() => creation.removePhoto(photo.id)}
                >
                  <X size={15} />
                </button>
              </li>
            ))}
          </ul>
        ) : null}
        {creation.photoError ? (
          <p className="field-error">{creation.photoError}</p>
        ) : null}
      </div>
    </div>
  );
}

/** Duplicate warning modal + upload progress / partial-failure panel. */
export function CreationStatus({ creation }: { creation: TicketCreation }) {
  return (
    <>
      {creation.duplicates ? (
        <Modal
          title="يوجد بلاغ مشابه مفتوح"
          onClose={creation.cancelDuplicates}
        >
          <p className="modal-desc">
            <AlertTriangle size={16} /> وجدنا بلاغات مفتوحة قد تكون عن المشكلة
            نفسها. يمكنك فتحها للاطلاع، أو متابعة إرسال بلاغ جديد إن كانت
            المشكلة مختلفة.
          </p>
          <ul className="duplicate-list">
            {creation.duplicates.map((duplicate) => (
              <li key={duplicate.id}>
                <a
                  href={`/customer/tickets/${duplicate.id}`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-link"
                >
                  بلاغ #{duplicate.id}: {duplicate.title}
                </a>
                <small>
                  {duplicate.maintenance_type} ·{' '}
                  {ticketStatusLabels[duplicate.status]} ·{' '}
                  {formatDateTime(duplicate.created_at)}
                </small>
              </li>
            ))}
          </ul>
          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-ghost"
              onClick={creation.cancelDuplicates}
            >
              إلغاء
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void creation.proceedDespiteDuplicates()}
            >
              متابعة الإرسال
            </button>
          </div>
        </Modal>
      ) : null}

      {creation.uploads.length > 0 &&
      (creation.phase === 'uploading' || creation.phase === 'partial') ? (
        <section
          className="card upload-panel"
          aria-label="حالة رفع الصور"
          aria-live="polite"
        >
          <h2 className="section-title">
            {creation.phase === 'partial'
              ? `أُنشئ البلاغ #${creation.createdTicket?.id} لكن تعذّر رفع بعض الصور`
              : 'جارٍ رفع الصور…'}
          </h2>
          {creation.phase === 'partial' ? (
            <p className="muted-note">
              أُنشئ بلاغك وتحقّقنا من ظهوره. أعد محاولة رفع الصور
              الفاشلة، أو انتقل إلى البلاغ وارفعها لاحقًا من قسم
              المرفقات. وإن ظهر شريط الحفظ المؤقت أعلى الصفحة فالحفظ
              تجريبي مؤقت حتى تُربط قاعدة بيانات دائمة.
            </p>
          ) : null}
          <ul className="upload-list">
            {creation.uploads.map((item) => (
              <li key={item.photoId}>
                {item.status === 'done' ? (
                  <CheckCircle2 size={17} className="upload-done" />
                ) : item.status === 'failed' ? (
                  <AlertTriangle size={17} className="upload-failed" />
                ) : (
                  <Loader2 size={17} className="spin" />
                )}
                <span className="upload-name" title={item.name}>
                  {item.name}
                </span>
                <small>
                  {item.status === 'done'
                    ? 'رُفعت'
                    : item.status === 'failed'
                      ? `فشل الرفع: ${item.error}`
                      : item.status === 'uploading'
                        ? 'جارٍ الرفع…'
                        : 'بانتظار الرفع'}
                </small>
              </li>
            ))}
          </ul>
          {creation.phase === 'partial' ? (
            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={creation.goToCreatedTicket}
              >
                الانتقال إلى البلاغ
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void creation.retryFailedUploads()}
              >
                إعادة محاولة رفع الصور الفاشلة
              </button>
            </div>
          ) : null}
        </section>
      ) : null}
    </>
  );
}

/** Visible choice between the two intake paths. */
export function IntakeChoice({ active }: { active: 'direct' | 'guided' }) {
  return (
    <div className="intake-choice" role="group" aria-label="طريقة إنشاء البلاغ">
      <Link
        to="/customer/tickets/new"
        className={`intake-option${active === 'direct' ? ' active' : ''}`}
        aria-current={active === 'direct' ? 'page' : undefined}
      >
        <PencilLine size={19} />
        <span>
          <strong>إرسال مباشر</strong>
          <small>اكتب وصف المشكلة مرة واحدة وراجع الملخص ثم أرسل.</small>
        </span>
      </Link>
      <Link
        to="/customer/assistant"
        className={`intake-option${active === 'guided' ? ' active' : ''}`}
        aria-current={active === 'guided' ? 'page' : undefined}
      >
        <Bot size={19} />
        <span>
          <strong>محادثة موجهة</strong>
          <small>اشرح المشكلة بالمحادثة وسنسألك عند الحاجة فقط.</small>
        </span>
      </Link>
    </div>
  );
}
