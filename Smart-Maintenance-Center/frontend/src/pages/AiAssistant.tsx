import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react';
import { Bot, Loader2, SendHorizonal } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { ErrorBanner, Spinner } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import type { AiStatus } from '../lib/types';

interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
}

/**
 * Customer AI assistant page.
 *
 * The assistant is not activated yet: the backend reports
 * `enabled: false` from GET /ai/status (and answers POST /ai/chat with
 * 501). This page therefore shows the server's status message honestly,
 * keeps the conversation area empty, and disables the input. The send
 * logic below is complete and will work unchanged once the backend
 * reports `enabled: true`; it is simply never reachable while disabled.
 */
export function AiAssistantPage() {
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(true);
  const [statusError, setStatusError] = useState('');

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState('');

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
  }, [messages, sending]);

  const enabled = status?.enabled === true;
  const inputDisabled = !enabled || sending;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    // Never call the chat endpoint while the assistant is disabled.
    if (!enabled || sending || !text) return;

    setChatError('');
    setDraft('');
    setMessages((current) => [
      ...current,
      { id: nextIdRef.current++, role: 'user', text },
    ]);
    setSending(true);
    try {
      const response = await api.aiChat(text);
      const reply = (response.reply || '').trim();
      setMessages((current) => [
        ...current,
        {
          id: nextIdRef.current++,
          role: 'assistant',
          text: reply || 'وصل رد فارغ من المساعد. حاول مرة أخرى.',
        },
      ]);
    } catch (err) {
      setChatError(errorMessage(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      <PageHead
        title="المساعد الذكي"
        subtitle="مساعد للإجابة عن أسئلتك ومساعدتك في بلاغات الصيانة."
      />

      {loadingStatus ? (
        <Spinner label="جارٍ التحقق من حالة المساعد الذكي…" />
      ) : statusError ? (
        <ErrorBanner message={statusError} onRetry={() => void loadStatus()} />
      ) : (
        <>
          {!enabled ? (
            <div className="notice-banner" role="status">
              {status?.message?.trim() ||
                'المساعد الذكي قيد الإعداد ولم يُفعّل بعد.'}
            </div>
          ) : null}

          <section className="card chat-card" aria-label="محادثة المساعد الذكي">
            <div className="chat-messages" aria-live="polite">
              {messages.length === 0 ? (
                <div className="chat-empty">
                  <span className="stat-icon tone-violet">
                    <Bot size={24} />
                  </span>
                  <p className="empty-title">لا توجد رسائل بعد</p>
                  <p className="empty-hint">
                    {enabled
                      ? 'اكتب سؤالك في الحقل بالأسفل لبدء المحادثة.'
                      : 'المساعد الذكي قيد الإعداد ولم يُفعّل بعد، وستظهر المحادثة هنا بعد تفعيله.'}
                  </p>
                </div>
              ) : (
                messages.map((message) => (
                  <div
                    key={message.id}
                    className={`chat-row chat-row-${message.role}`}
                  >
                    <div className={`chat-bubble chat-bubble-${message.role}`}>
                      {message.text}
                    </div>
                  </div>
                ))
              )}
              {sending ? (
                <div className="chat-row chat-row-assistant">
                  <div className="chat-bubble chat-bubble-assistant chat-typing">
                    <Loader2 className="spin" size={16} />
                    جارٍ كتابة الرد…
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
              <label className="sr-only" htmlFor="ai-assistant-input">
                رسالتك إلى المساعد الذكي
              </label>
              <textarea
                id="ai-assistant-input"
                name="ai-assistant-message"
                rows={2}
                value={draft}
                maxLength={2000}
                placeholder={
                  enabled
                    ? 'اكتب سؤالك هنا…'
                    : 'المساعد الذكي قيد الإعداد ولم يُفعّل بعد'
                }
                onChange={(event) => setDraft(event.target.value)}
                disabled={inputDisabled}
              />
              <button
                type="submit"
                className="btn btn-primary chat-send"
                disabled={inputDisabled || draft.trim().length === 0}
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
        </>
      )}
    </>
  );
}
