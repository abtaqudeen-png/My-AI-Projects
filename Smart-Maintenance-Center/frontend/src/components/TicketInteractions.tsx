import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Download,
  FileText,
  Image as ImageIcon,
  Loader2,
  Lock,
  MessageSquare,
  Paperclip,
  Send,
  Star,
  Trash2,
  Upload,
} from 'lucide-react';
import { ConfirmModal, EmptyState, useToast } from './ui';
import { api, errorMessage } from '../lib/api';
import {
  attachmentCategoryLabels,
  formatDateTime,
  roleLabels,
} from '../lib/labels';
import type {
  AttachmentCategory,
  AttachmentList,
  CommentVisibility,
  Ticket,
  TicketAttachment,
  TicketComment,
  TicketRating,
  User,
} from '../lib/types';

const CATEGORIES: AttachmentCategory[] = ['before', 'after', 'other'];

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} بايت`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} كيلوبايت`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} ميغابايت`;
}

function Stars({ value }: { value: number }) {
  return (
    <span className="stars" aria-label={`${value} من 5`}>
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          size={17}
          className={star <= value ? 'star-filled' : 'star-empty'}
          fill={star <= value ? 'currentColor' : 'none'}
        />
      ))}
    </span>
  );
}

function AttachmentPreview({
  ticketId,
  attachment,
}: {
  ticketId: number;
  attachment: TicketAttachment;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!attachment.is_image) return;
    let objectUrl: string | null = null;
    let cancelled = false;
    api
      .attachmentBlob(ticketId, attachment.id, true)
      .then((blob) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [ticketId, attachment.id, attachment.is_image]);

  if (!attachment.is_image) {
    return (
      <div className="attachment-thumb attachment-thumb-pdf">
        <FileText size={34} />
        <span>PDF</span>
      </div>
    );
  }
  if (failed) {
    return (
      <div className="attachment-thumb">
        <ImageIcon size={30} />
        <span>تعذّرت المعاينة</span>
      </div>
    );
  }
  if (!url) {
    return (
      <div className="attachment-thumb">
        <Loader2 className="spin" size={24} />
      </div>
    );
  }
  return (
    <img
      className="attachment-thumb attachment-thumb-img"
      src={url}
      alt={attachment.original_filename}
      loading="lazy"
    />
  );
}

export function TicketInteractions({
  ticket,
  user,
  onChanged,
}: {
  ticket: Ticket;
  user: User;
  onChanged: () => void;
}) {
  const toast = useToast();
  const [comments, setComments] = useState<TicketComment[]>([]);
  const [attachmentList, setAttachmentList] =
    useState<AttachmentList | null>(null);
  const [ratings, setRatings] = useState<TicketRating[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const [commentBody, setCommentBody] = useState('');
  const [visibility, setVisibility] =
    useState<CommentVisibility>('shared');
  const [commentBusy, setCommentBusy] = useState(false);
  const [commentError, setCommentError] = useState('');

  const [category, setCategory] = useState<AttachmentCategory>('before');
  const [file, setFile] = useState<File | null>(null);
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [toDelete, setToDelete] = useState<TicketAttachment | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);

  const currentRating =
    ratings.find(
      (rating) =>
        !rating.is_pre_reopen &&
        rating.completion_number ===
          Math.max(ticket.completion_count, 1),
    ) ?? null;
  const [stars, setStars] = useState(0);
  const [ratingComment, setRatingComment] = useState('');
  const [ratingBusy, setRatingBusy] = useState(false);
  const [ratingError, setRatingError] = useState('');

  const load = useCallback(async () => {
    try {
      const [commentData, attachmentData, ratingData] =
        await Promise.all([
          api.listComments(ticket.id),
          api.listAttachments(ticket.id),
          api.listRatings(ticket.id),
        ]);
      setComments(commentData);
      setAttachmentList(attachmentData);
      setRatings(ratingData);
      setLoadError('');
    } catch (err) {
      setLoadError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [ticket.id]);

  useEffect(() => {
    setLoading(true);
    void load();
    // Reload when the ticket lifecycle moves (complete/reopen) so the
    // rating form and closed/open thread states stay truthful.
  }, [load, ticket.status, ticket.completion_count, ticket.reopen_count]);

  useEffect(() => {
    if (currentRating) {
      setStars(currentRating.stars);
      setRatingComment(currentRating.comment ?? '');
    } else {
      setStars(0);
      setRatingComment('');
    }
    // Only reseed the form when the rated completion changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentRating?.id, ticket.completion_count]);

  const cancelled = ticket.status === 'cancelled';
  const completed = ticket.status === 'completed';
  const canPostShared = !cancelled;
  const canPostInternal =
    user.role !== 'customer' && (!cancelled || user.role === 'admin');
  const canUpload = !cancelled || user.role === 'admin';
  const attachments = attachmentList?.attachments ?? [];
  const maxBytes = attachmentList?.max_file_bytes ?? 5 * 1024 * 1024;
  const maxPerTicket = attachmentList?.max_per_ticket ?? 20;

  const submitComment = async () => {
    const body = commentBody.trim();
    if (!body) {
      setCommentError('اكتب نص التعليق أولًا.');
      return;
    }
    setCommentBusy(true);
    setCommentError('');
    try {
      const created = await api.addComment(ticket.id, body, visibility);
      setComments((prev) => [...prev, created]);
      setCommentBody('');
      toast(
        'success',
        visibility === 'internal'
          ? 'أُضيفت الملاحظة الداخلية (لا تظهر للعميل).'
          : 'أُضيف التعليق وأُبلغت الأطراف الأخرى.',
      );
      window.dispatchEvent(new Event('smc:notifications-changed'));
      onChanged();
    } catch (err) {
      setCommentError(errorMessage(err));
    } finally {
      setCommentBusy(false);
    }
  };

  const submitUpload = async () => {
    if (!file) {
      setUploadError('اختر صورة أو ملف PDF أولًا.');
      return;
    }
    if (file.size > maxBytes) {
      setUploadError(
        `حجم الملف يتجاوز الحد المسموح (${formatSize(maxBytes)}).`,
      );
      return;
    }
    if (
      !file.type.startsWith('image/') &&
      file.type !== 'application/pdf'
    ) {
      setUploadError('المرفقات صور أو PDF فقط.');
      return;
    }
    setUploadBusy(true);
    setUploadError('');
    try {
      await api.uploadAttachment(ticket.id, file, category);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      await load();
      toast('success', 'رُفع المرفق وأُبلغت الأطراف الأخرى.');
      window.dispatchEvent(new Event('smc:notifications-changed'));
      onChanged();
    } catch (err) {
      setUploadError(errorMessage(err));
    } finally {
      setUploadBusy(false);
    }
  };

  const download = async (attachment: TicketAttachment) => {
    try {
      const blob = await api.attachmentBlob(ticket.id, attachment.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = attachment.original_filename;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast('error', errorMessage(err));
    }
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    setDeleteBusy(true);
    try {
      await api.deleteAttachment(ticket.id, toDelete.id);
      setToDelete(null);
      await load();
      toast('success', 'حُذف المرفق وسُجّل الحذف في السجل والتدقيق.');
      onChanged();
    } catch (err) {
      toast('error', errorMessage(err));
    } finally {
      setDeleteBusy(false);
    }
  };

  const submitRating = async () => {
    if (stars < 1) {
      setRatingError('اختر عدد النجوم أولًا.');
      return;
    }
    setRatingBusy(true);
    setRatingError('');
    try {
      await api.rateTicket(ticket.id, stars, ratingComment);
      await load();
      toast(
        'success',
        currentRating
          ? 'حُدّث تقييمك بنجاح.'
          : 'شكرًا، سُجّل تقييمك بنجاح.',
      );
      window.dispatchEvent(new Event('smc:notifications-changed'));
      onChanged();
    } catch (err) {
      setRatingError(errorMessage(err));
    } finally {
      setRatingBusy(false);
    }
  };

  if (loading) {
    return (
      <section className="card">
        <p className="muted-note">
          <Loader2 className="spin" size={16} /> جارٍ تحميل التعليقات
          والمرفقات…
        </p>
      </section>
    );
  }
  if (loadError) {
    return (
      <section className="card">
        <p className="field-error">{loadError}</p>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => void load()}
        >
          إعادة المحاولة
        </button>
      </section>
    );
  }

  return (
    <>
      {/* ---------------- Rating ---------------- */}
      {completed || ratings.length > 0 ? (
        <section className="card">
          <h2 className="section-title">
            <Star size={18} /> تقييم العميل للخدمة
          </h2>
          {ratings.length === 0 ? (
            <p className="muted-note">لم يُقيَّم هذا البلاغ بعد.</p>
          ) : (
            <ul className="rating-list">
              {ratings.map((rating) => (
                <li key={rating.id}>
                  <div className="rating-head">
                    <Stars value={rating.stars} />
                    <strong>{rating.stars} من 5</strong>
                    {rating.is_pre_reopen ? (
                      <span className="badge badge-warn">
                        قبل إعادة الفتح
                      </span>
                    ) : null}
                    <small>
                      الإنهاء رقم {rating.completion_number}
                      {rating.technician_name
                        ? ` · الفني ${rating.technician_name}`
                        : ''}
                      {' · '}
                      {formatDateTime(rating.updated_at)}
                    </small>
                  </div>
                  {rating.comment ? <p>{rating.comment}</p> : null}
                </li>
              ))}
            </ul>
          )}
          {completed && user.role === 'customer' ? (
            <div className="rating-form">
              <p className="muted-note">
                {currentRating
                  ? 'يمكنك تعديل تقييمك حتى إعادة فتح البلاغ.'
                  : 'قيّم الخدمة بعد اكتمال البلاغ.'}
              </p>
              <div
                className="star-picker"
                role="radiogroup"
                aria-label="عدد النجوم"
              >
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    key={value}
                    type="button"
                    role="radio"
                    aria-checked={stars === value}
                    aria-label={`${value} من 5`}
                    className={`star-btn${
                      value <= stars ? ' star-btn-active' : ''
                    }`}
                    onClick={() => {
                      setStars(value);
                      setRatingError('');
                    }}
                  >
                    <Star
                      size={28}
                      fill={value <= stars ? 'currentColor' : 'none'}
                    />
                  </button>
                ))}
              </div>
              <label className="field">
                <span>تعليق على التقييم (اختياري)</span>
                <textarea
                  rows={2}
                  maxLength={1000}
                  value={ratingComment}
                  onChange={(event) => setRatingComment(event.target.value)}
                  placeholder="كيف كانت الخدمة؟"
                />
              </label>
              {ratingError ? (
                <p className="field-error">{ratingError}</p>
              ) : null}
              <button
                type="button"
                className="btn btn-primary"
                disabled={ratingBusy}
                onClick={() => void submitRating()}
              >
                {ratingBusy ? (
                  <Loader2 className="spin" size={17} />
                ) : (
                  <Star size={17} />
                )}
                {currentRating ? 'حفظ تعديل التقييم' : 'إرسال التقييم'}
              </button>
            </div>
          ) : null}
        </section>
      ) : null}

      {/* ---------------- Attachments ---------------- */}
      <section className="card">
        <h2 className="section-title">
          <Paperclip size={18} /> المرفقات: قبل الإصلاح / بعد الإصلاح
        </h2>
        {attachmentList?.demo_mode ? (
          <p className="demo-warning" role="note">
            وضع تجريبي: المرفقات مؤقتة وستُفقد عند إعادة تشغيل الخادم
            حتى يُربط تخزين دائم. لا ترفع ملفات حقيقية مهمة هنا.
          </p>
        ) : null}
        <p className="muted-note">
          صور (JPG/PNG/GIF/WebP) أو PDF فقط، حتى {formatSize(maxBytes)}{' '}
          للملف و{maxPerTicket} مرفقًا للبلاغ. المرفقات لا تُفتح إلا
          بتسجيل الدخول ولأطراف البلاغ فقط.
        </p>
        {attachments.length === 0 ? (
          <EmptyState
            title="لا مرفقات بعد"
            hint="ارفع صورة قبل الإصلاح وصورة بعده لتوثيق العمل."
          />
        ) : (
          CATEGORIES.map((group) => {
            const items = attachments.filter(
              (attachment) => attachment.category === group,
            );
            if (items.length === 0) return null;
            return (
              <div key={group} className="attachment-group">
                <h3>{attachmentCategoryLabels[group]}</h3>
                <ul className="attachment-grid">
                  {items.map((attachment) => (
                    <li key={attachment.id} className="attachment-card">
                      <AttachmentPreview
                        ticketId={ticket.id}
                        attachment={attachment}
                      />
                      <div className="attachment-meta">
                        <strong title={attachment.original_filename}>
                          {attachment.original_filename}
                        </strong>
                        <small>
                          {attachmentCategoryLabels[attachment.category]}
                          {' · '}
                          {formatSize(attachment.size_bytes)}
                        </small>
                        <small>
                          {attachment.uploader_name ?? 'مستخدم'}
                          {attachment.uploader_role
                            ? ` (${roleLabels[attachment.uploader_role]})`
                            : ''}
                          {' · '}
                          {formatDateTime(attachment.created_at)}
                        </small>
                      </div>
                      <div className="attachment-actions">
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => void download(attachment)}
                        >
                          <Download size={15} /> تنزيل
                        </button>
                        {user.role === 'admin' ||
                        attachment.uploader_id === user.id ? (
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            onClick={() => setToDelete(attachment)}
                          >
                            <Trash2 size={15} /> حذف
                          </button>
                        ) : null}
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })
        )}

        {canUpload ? (
          <div className="upload-form">
            <label className="field">
              <span>تصنيف المرفق</span>
              <select
                value={category}
                onChange={(event) =>
                  setCategory(event.target.value as AttachmentCategory)
                }
              >
                {CATEGORIES.map((value) => (
                  <option key={value} value={value}>
                    {attachmentCategoryLabels[value]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>الملف (يمكنك التصوير بكاميرا الهاتف)</span>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*,.pdf,application/pdf"
                onChange={(event) => {
                  setFile(event.target.files?.[0] ?? null);
                  setUploadError('');
                }}
              />
            </label>
            {file ? (
              <p className="muted-note">
                {file.name} · {formatSize(file.size)}
              </p>
            ) : null}
            {uploadError ? (
              <p className="field-error">{uploadError}</p>
            ) : null}
            <button
              type="button"
              className="btn btn-primary"
              disabled={uploadBusy || attachments.length >= maxPerTicket}
              onClick={() => void submitUpload()}
            >
              {uploadBusy ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <Upload size={17} />
              )}
              {uploadBusy ? 'جارٍ الرفع…' : 'رفع المرفق'}
            </button>
            {attachments.length >= maxPerTicket ? (
              <p className="field-error">
                وصل البلاغ إلى الحد الأقصى للمرفقات ({maxPerTicket})؛
                احذف مرفقًا قبل إضافة آخر.
              </p>
            ) : null}
          </div>
        ) : (
          <p className="muted-note">
            البلاغ ملغى؛ رفع المرفقات مغلق، ويمكن للإدارة فقط إضافة
            مرفق.
          </p>
        )}
      </section>

      {/* ---------------- Comments ---------------- */}
      <section className="card" id="ticket-comments">
        <h2 className="section-title">
          <MessageSquare size={18} /> التعليقات داخل البلاغ
        </h2>
        {comments.length === 0 ? (
          <EmptyState
            title="لا تعليقات بعد"
            hint="تواصل هنا مع أطراف البلاغ بدل وسائل خارجية."
          />
        ) : (
          <ol className="comment-thread">
            {comments.map((comment) => (
              <li
                key={comment.id}
                className={
                  comment.visibility === 'internal'
                    ? 'comment comment-internal'
                    : 'comment'
                }
              >
                <div className="comment-head">
                  <strong>{comment.author_name ?? 'مستخدم'}</strong>
                  {comment.author_role ? (
                    <span className="badge badge-plain">
                      {roleLabels[comment.author_role]}
                    </span>
                  ) : null}
                  {comment.visibility === 'internal' ? (
                    <span className="badge badge-internal">
                      <Lock size={12} /> ملاحظة داخلية — لا تظهر للعميل
                    </span>
                  ) : null}
                  <small>{formatDateTime(comment.created_at)}</small>
                </div>
                <p>{comment.body}</p>
              </li>
            ))}
          </ol>
        )}

        {canPostShared || canPostInternal ? (
          <div className="comment-form">
            {user.role !== 'customer' ? (
              <div
                className="visibility-toggle"
                role="radiogroup"
                aria-label="نوع التعليق"
              >
                <button
                  type="button"
                  role="radio"
                  aria-checked={visibility === 'shared'}
                  className={
                    visibility === 'shared'
                      ? 'btn btn-primary btn-sm'
                      : 'btn btn-ghost btn-sm'
                  }
                  disabled={!canPostShared}
                  onClick={() => setVisibility('shared')}
                >
                  تعليق مشترك (يراه العميل)
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={visibility === 'internal'}
                  className={
                    visibility === 'internal'
                      ? 'btn btn-primary btn-sm'
                      : 'btn btn-ghost btn-sm'
                  }
                  disabled={!canPostInternal}
                  onClick={() => setVisibility('internal')}
                >
                  <Lock size={14} /> ملاحظة داخلية (إدارة وفني فقط)
                </button>
              </div>
            ) : null}
            <label className="field">
              <span>
                {visibility === 'internal' && user.role !== 'customer'
                  ? 'نص الملاحظة الداخلية'
                  : 'تعليقك'}
              </span>
              <textarea
                rows={3}
                maxLength={2000}
                value={commentBody}
                onChange={(event) => {
                  setCommentBody(event.target.value);
                  setCommentError('');
                }}
                placeholder={
                  completed
                    ? 'تعليق متابعة بعد الإنهاء…'
                    : 'اكتب تعليقك هنا…'
                }
              />
            </label>
            {commentError ? (
              <p className="field-error">{commentError}</p>
            ) : null}
            <div className="comment-form-actions">
              <button
                type="button"
                className="btn btn-primary"
                disabled={commentBusy}
                onClick={() => void submitComment()}
              >
                {commentBusy ? (
                  <Loader2 className="spin" size={17} />
                ) : (
                  <Send size={17} />
                )}
                إرسال
              </button>
              <small className="muted-note">
                لا يمكن تعديل التعليقات أو حذفها بعد إرسالها.
              </small>
            </div>
          </div>
        ) : (
          <p className="muted-note">
            البلاغ ملغى؛ التعليقات المشتركة مغلقة، ويمكن للإدارة فقط
            إضافة ملاحظة داخلية.
          </p>
        )}
      </section>

      {toDelete ? (
        <ConfirmModal
          title="حذف المرفق"
          description={`سيُحذف «${toDelete.original_filename}» نهائيًا ويُسجَّل الحذف في سجل البلاغ وسجل التدقيق.`}
          submitLabel="تأكيد الحذف"
          danger
          busy={deleteBusy}
          onCancel={() => setToDelete(null)}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </>
  );
}
