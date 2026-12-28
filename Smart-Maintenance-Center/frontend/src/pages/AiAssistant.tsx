import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react';
import { useNavigate } from 'react-router-dom';
import { Bot, Loader2, SendHorizonal } from 'lucide-react';
import { PageHead } from '../components/Layout';
import { TicketSummary } from '../components/TicketSummary';
import { ErrorBanner, Spinner, useToast } from '../components/ui';
import { api, errorMessage } from '../lib/api';
import type { AiStatus, TicketAnalysis } from '../lib/types';

interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  text: string;
}

/**
 * Guided conversation for creating a ticket.
 *
 * Honest labeling: the AI assistant itself is not enabled yet (the
 * backend reports enabled=false from GET /ai/status). What works here
 * is a rule-based guided conversation on the server: it extracts what
 * the customer mentioned, asks at most one clarifying question when
 * the fault type is unknown, shows the unified summary, and creates
 * the ticket only after the customer presses «إرسال طلب الصيانة».
 * Critical safety cases escalate immediately with fixed instructions.
 */
export function AiAssistantPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(true);
  const [statusError, setStatusError] = useState('');

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [customerMessages, setCustomerMessages] = useState<string[]>([]);
  const [summary, setSummary] = useState<TicketAnalysis | null>(null);
  const [ready, setReady] = useState(false);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [confirming, setConfirming] = useState(false);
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

  const confirm = async () => {
    if (!summary || !ready) return;
    setConfirming(true);
    setChatError('');
    try {
      const ticket = await api.createTicket({
        description: summary.description,
        confirmed: true,
      });
      toast(
        'success',
        summary.is_emergency
          ? `تم إرسال طلبك رقم ${ticket.id} وصُعّد فورًا إلى الإدارة كحالة حرجة.`
          : `تم إنشاء الطلب رقم ${ticket.id} بنجاح.`,
      );
      navigate(`/customer/tickets/${ticket.id}`, { replace: true });
    } catch (err) {
      setChatError(errorMessage(err));
    } finally {
      setConfirming(false);
    }
  };

  const restart = () => {
    setMessages([]);
    setCustomerMessages([]);
    setSummary(null);
    setReady(false);
    setDraft('');
    setChatError('');
  };

  return (
    <>
      <PageHead
        title="المساعد الذكي"
        subtitle="اشرح المشكلة بكلماتك، وستجمع المحادثة الموجهة المعلومات اللازمة وتعرض ملخصًا قبل الإرسال."
      />

      {loadingStatus ? (
        <Spinner label="جارٍ التحقق من حالة المساعد الذكي…" />
      ) : statusError ? (
        <ErrorBanner message={statusError} onRetry={() => void loadStatus()} />
      ) : (
        <>
          {status?.enabled !== true ? (
            <div className="notice-banner" role="status">
              المحادثة أدناه موجهة بقواعد النظام، ويقترح نموذج ML تجريبي
              تصنيف البلاغ ودرجة ثقته في ملخص المراجعة قبل الإرسال. قواعد
              النظام هي التي تحسم النوع والخطورة والأولوية، ولا يوجد نموذج
              لغوي (LLM) في هذه المرحلة.
            </div>
          ) : null}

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
            <TicketSummary
              summary={summary}
              busy={confirming}
              onEdit={restart}
              onConfirm={() => void confirm()}
            />
          ) : null}
        </>
      )}
    </>
  );
}
