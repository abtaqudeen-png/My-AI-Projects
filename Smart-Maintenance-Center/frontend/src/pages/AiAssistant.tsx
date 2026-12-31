import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Bot,
  ClipboardPlus,
  Headset,
  Loader2,
  SendHorizonal,
} from 'lucide-react';
import { PageHead } from '../components/Layout';
import {
  CreationExtras,
  CreationStatus,
  useTicketCreation,
} from '../components/TicketCreation';
import { TicketSummary } from '../components/TicketSummary';
import { ErrorBanner, Spinner, useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import type { AiStatus, AiTicketDraft, TicketAnalysis } from '../lib/types';

interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
  draft?: AiTicketDraft | null;
}

/** Compose the editable ticket description from an extracted draft. */
function draftDescription(draft: AiTicketDraft): string {
  const lines = [draft.description.trim()];
  if (draft.fault_location?.trim()) {
    lines.push(`المكان: ${draft.fault_location.trim()}`);
  }
  if (draft.started_since?.trim()) {
    lines.push(`بدأت المشكلة: ${draft.started_since.trim()}`);
  }
  return lines.join('\n');
}

/**
 * Guided conversation for creating a ticket.
 *
 * Honest labeling: when the backend reports enabled=false from
 * GET /ai/status, what works here is a rule-based guided conversation
 * on the server: it extracts what
 * the customer mentioned, asks at most one clarifying question when
 * the fault type is unknown, shows the unified summary, and creates
 * the ticket only after the customer presses «إرسال طلب الصيانة».
 * Critical safety cases escalate immediately with fixed instructions.
 * «التحدث مع موظف» records a real handoff request for the admin
 * team (POST /ai/handoff); it is not a live chat.
 */
export function AiAssistantPage() {
  const toast = useToast();
  const navigate = useNavigate();
  const creation = useTicketCreation();
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(true);
  const [statusError, setStatusError] = useState('');

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [customerMessages, setCustomerMessages] = useState<string[]>([]);
  const [summary, setSummary] = useState<TicketAnalysis | null>(null);
  const [ready, setReady] = useState(false);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState('');
  const [handoffMessage, setHandoffMessage] = useState('');
  const [handoffBusy, setHandoffBusy] = useState(false);
  const [handoffResult, setHandoffResult] = useState('');
  const [showHandoff, setShowHandoff] = useState(false);
  const [latestDraft, setLatestDraft] = useState<AiTicketDraft | null>(null);
  const [conversationId, setConversationId] = useState<number | undefined>();

  const nextIdRef = useRef(1);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const loadStatus = useCallback(async () => {
    setLoadingStatus(true);
    setStatusError('');
    try {
      setStatus(await api.aiStatus());
    } catch (err) {
      setStatus(null);
      setStatusError(errorMessage(err));
    } finally {
      setLoadingStatus(false);
    }
  }, []);

  useEffect(() => {
    void loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, sending, summary]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    if (sending || !text) return;
    setChatError('');
    setDraft('');
    const nextCustomerMessages = [...customerMessages, text];
    setCustomerMessages(nextCustomerMessages);
    setMessages((current) => [
      ...current,
      { id: nextIdRef.current++, role: 'user', text },
    ]);
    setSending(true);
    try {
      if (status?.enabled === true) {
        const response = await api.aiChat(text, conversationId);
        setConversationId(response.conversation_id);
        if (response.draft?.description) {
          setLatestDraft(response.draft);
        }
        // Complete information: go straight to the prefilled ticket
        // page for review and sending. No button to hunt for.
        if (response.draft?.description && response.draft.ready_for_review) {
          const description = draftDescription(response.draft);
          try {
            sessionStorage.setItem('ai-ticket-draft', description);
          } catch {
            // Navigation state alone still carries it.
          }
          toast('success', 'اكتملت المعلومات، راجع بلاغك وأرسله.');
          navigate('/customer/tickets/new', {
            state: { draftDescription: description, fromAssistant: true },
          });
          return;
        }
        setMessages((current) => [
          ...current,
          {
            id: nextIdRef.current++,
            role: 'assistant',
            text: response.reply,
            draft: response.draft,
          },
        ]);
        return;
      }
      const response = await api.converseTicket(nextCustomerMessages);
      setSummary(response.summary);
      setReady(response.ready_to_confirm);
      setMessages((current) => [
        ...current,
        { id: nextIdRef.current++, role: 'assistant', text: response.reply },
      ]);
    } catch (err) {
      setChatError(errorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const requestHandoff = async () => {
    setHandoffBusy(true);
    setChatError('');
    try {
      const result = await api.aiHandoff(handoffMessage);
      setHandoffResult(result.message);
      setHandoffMessage('');
      toast(
        'success',
        result.deduplicated
          ? 'طلبك السابق للتحدث مع موظف ما زال مسجلًا لدى الإدارة.'
          : 'تم تسجيل طلبك للتحدث مع موظف لدى الإدارة.',
      );
    } catch (err) {
      setChatError(errorMessage(err));
    } finally {
      setHandoffBusy(false);
    }
  };

  const restart = () => {
    setMessages([]);
    setCustomerMessages([]);
    setSummary(null);
    setReady(false);
    setConversationId(undefined);
    setLatestDraft(null);
    setDraft('');
    setChatError('');
  };

  return (
    <>
      <PageHead
        title="المساعد الذكي"
        actions={
          <Link to="/customer/tickets/new" className="btn btn-ghost">
            بلاغ مباشر
          </Link>
        }
      />

      {loadingStatus ? (
        <Spinner label="جارٍ التحقق من حالة المساعد الذكي…" />
      ) : statusError ? (
        <ErrorBanner message={statusError} onRetry={() => void loadStatus()} />
      ) : (
        <>
          <p className="muted-note">
            اشرح المشكلة، وعند اكتمال المعلومات ننقلك لمراجعة البلاغ
            وإرساله. لا تكتب اسمك أو هاتفك هنا.
          </p>

          <section className="card chat-card" aria-label="محادثة إنشاء طلب صيانة">
            <div className="chat-messages" aria-live="polite">
              {messages.length === 0 ? (
                <div className="chat-empty">
                  <span className="stat-icon tone-violet">
                    <Bot size={24} />
                  </span>
                  <p className="empty-title">اشرح المشكلة بكلماتك</p>
                  <p className="empty-hint">
                    مثال: «تسرب ماء من سقف الحمام منذ الصباح».
                  </p>
                </div>
              ) : (
                messages.map((message) => (
                  <div key={message.id}>
                    <div className={`chat-row chat-row-${message.role}`}>
                      <div className={`chat-bubble chat-bubble-${message.role}`}>
                        {message.text}
                      </div>
                    </div>
                  </div>
                ))
              )}
              {sending ? (
                <div className="chat-row chat-row-assistant">
                  <div className="chat-bubble chat-bubble-assistant chat-typing">
                    <Loader2 className="spin" size={16} />
                    جارٍ تحليل رسالتك…
                  </div>
                </div>
              ) : null}
              <div ref={messagesEndRef} />
            </div>

            {chatError ? (
              <div className="error-banner" role="alert">
                {chatError}
              </div>
            ) : null}

            {latestDraft?.description ? (
              <div className="chat-draft-bar">
                <Link
                  to="/customer/tickets/new"
                  state={{ draftDescription: draftDescription(latestDraft) }}
                  className="btn btn-primary"
                  onClick={() => {
                    try {
                      sessionStorage.setItem(
                        'ai-ticket-draft',
                        draftDescription(latestDraft),
                      );
                    } catch {
                      // Navigation state alone still carries it.
                    }
                  }}
                >
                  <ClipboardPlus size={17} />
                  إنشاء البلاغ الآن
                </Link>
              </div>
            ) : null}

            <form className="chat-form" onSubmit={submit}>
              <label className="sr-only" htmlFor="guided-chat-input">
                رسالتك
              </label>
              <textarea
                id="guided-chat-input"
                rows={2}
                value={draft}
                maxLength={2000}
                placeholder="اكتب وصف المشكلة أو إجابتك هنا…"
                onChange={(event) => setDraft(event.target.value)}
                disabled={sending}
              />
              <button
                type="submit"
                className="btn btn-primary chat-send"
                disabled={sending || draft.trim().length === 0}
              >
                {sending ? (
                  <Loader2 className="spin" size={17} />
                ) : (
                  <SendHorizonal size={17} />
                )}
                إرسال
              </button>
            </form>
          </section>

          {summary && ready ? (
            <>
              <TicketSummary
                summary={summary}
                busy={creation.busy || creation.phase === 'partial'}
                busyLabel={
                  creation.phase === 'checking'
                    ? 'جارٍ التحقق من بلاغات مشابهة…'
                    : creation.phase === 'uploading'
                      ? 'جارٍ رفع الصور…'
                      : 'جارٍ إرسال الطلب…'
                }
                onEdit={restart}
                onConfirm={() => void creation.submit(summary)}
              >
                <CreationExtras
                  creation={creation}
                  disabled={creation.busy || creation.phase === 'partial'}
                />
              </TicketSummary>
              <CreationStatus creation={creation} />
              {creation.error ? (
                <div className="error-banner" role="alert">
                  {creation.error}
                </div>
              ) : null}
            </>
          ) : null}

          {showHandoff ? (
            <section className="card form-card" aria-label="التحدث مع موظف">
              <label className="field">
                <span>رسالة للموظف (اختياري)</span>
                <textarea
                  rows={2}
                  value={handoffMessage}
                  maxLength={2000}
                  disabled={handoffBusy}
                  placeholder="ما تحتاج مساعدة فيه…"
                  onChange={(event) => setHandoffMessage(event.target.value)}
                />
              </label>
              {handoffResult ? (
                <div className="notice-banner" role="status">
                  {handoffResult}
                </div>
              ) : null}
              <div className="form-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={handoffBusy}
                  onClick={() => void requestHandoff()}
                >
                  {handoffBusy ? (
                    <Loader2 className="spin" size={17} />
                  ) : (
                    <Headset size={17} />
                  )}
                  إرسال الطلب للإدارة
                </button>
              </div>
            </section>
          ) : (
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => setShowHandoff(true)}
            >
              <Headset size={16} /> التحدث مع موظف
            </button>
          )}
        </>
      )}
    </>
  );
}
