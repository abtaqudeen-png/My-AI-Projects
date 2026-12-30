import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react';
import { Link } from 'react-router-dom';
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
  IntakeChoice,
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
    setDraft('');
    setChatError('');
  };

  return (
    <>
      <PageHead
        title="المساعد الذكي"
        subtitle="اشرح المشكلة بكلماتك، وستجمع المحادثة الموجهة المعلومات اللازمة وتعرض ملخصًا قبل الإرسال."
      />

      <IntakeChoice active="guided" />

      {loadingStatus ? (
        <Spinner label="جارٍ التحقق من حالة المساعد الذكي…" />
      ) : statusError ? (
        <ErrorBanner message={statusError} onRetry={() => void loadStatus()} />
      ) : (
        <>
          {status?.enabled !== true ? (
            <div className="notice-banner" role="status">
              هذه محادثة موجهة تساعدك على شرح المشكلة خطوة بخطوة، ثم يعرض
              النظام ملخصًا بتصنيفه لنوع العطل والخطورة والأولوية لمراجعته
              قبل الإرسال. لن يُرسل أي بلاغ قبل تأكيدك.
            </div>
          ) : (
            <div className="notice-banner" role="status">
              المساعد الذكي مفعّل لفهم وصفك واستخلاص مسودة فقط؛ لا ينشئ
              بلاغًا ولا يقرر نوع العطل أو الخطورة أو الأولوية، فقواعد
              النظام تحسمها. حين تظهر مسودة، اضغط «إنشاء بلاغ من هذه
              المسودة» أسفل الرد لتنتقل بها معبّأة إلى المراجعة، ثم راجع
              الملخص وأكّد الإرسال. تُرسل رسائلك في هذه المحادثة إلى مزود
              النموذج دون اسمك أو هاتفك أو عنوانك، فلا تكتبها في رسائلك.
            </div>
          )}

          <section className="card chat-card" aria-label="محادثة إنشاء طلب صيانة">
            <div className="chat-messages" aria-live="polite">
              {messages.length === 0 ? (
                <div className="chat-empty">
                  <span className="stat-icon tone-violet">
                    <Bot size={24} />
                  </span>
                  <p className="empty-title">اشرح المشكلة بكلماتك</p>
                  <p className="empty-hint">
                    مثال: «يوجد تسرب ماء من سقف الحمام منذ الصباح». لن نسألك
                    عن رقم المبنى أو الشقة أو نوع العطل.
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
                    {message.role === 'assistant' &&
                    message.draft?.description ? (
                      <div className="chat-draft-action">
                        <Link
                          to="/customer/tickets/new"
                          state={{
                            draftDescription: draftDescription(message.draft),
                          }}
                          className="btn btn-primary"
                          onClick={() => {
                            try {
                              sessionStorage.setItem(
                                'ai-ticket-draft',
                                draftDescription(message.draft!),
                              );
                            } catch {
                              // Navigation state alone still carries it.
                            }
                          }}
                        >
                          <ClipboardPlus size={17} />
                          إنشاء بلاغ من هذه المسودة
                        </Link>
                        <span className="empty-hint">
                          ستنتقل بالوصف معبّأً لمراجعته وتحريره، ولن يُرسل
                          البلاغ قبل تأكيدك.
                        </span>
                      </div>
                    ) : null}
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

          <section className="card form-card" aria-label="التحدث مع موظف">
            <h2 className="section-title">
              <Headset size={19} /> التحدث مع موظف
            </h2>
            <p className="muted-note">
              إن لم تساعدك المحادثة، اطلب أن يتواصل معك موظف من الإدارة.
              هذا الطلب يُسجَّل لدى الإدارة للمتابعة، وليس محادثة مباشرة
              فورية.
            </p>
            <label className="field">
              <span>رسالة للموظف (اختياري)</span>
              <textarea
                rows={3}
                value={handoffMessage}
                maxLength={2000}
                disabled={handoffBusy}
                placeholder="اكتب باختصار ما تحتاج مساعدة فيه…"
                onChange={(event) => setHandoffMessage(event.target.value)}
              />
            </label>
            {handoffResult ? (
              <div className="notice-banner" role="status">
                {handoffResult}
              </div>
            ) : null}
            <p className="muted-note">
              ملاحظة خصوصية: محادثتك هنا محفوظة في حسابك، وطلب التحدث مع
              موظف ورسالتك يطلع عليهما فريق الإدارة لمتابعتك.
            </p>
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
                التحدث مع موظف
              </button>
            </div>
          </section>
        </>
      )}
    </>
  );
}
