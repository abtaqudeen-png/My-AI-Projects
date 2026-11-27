import os
import time
import logging
from dotenv import load_dotenv
from groq import Groq
from database.restaurant_profile import RESTAURANT_PROFILE
from research.competitors_data import get_competitors

load_dotenv()

logger = logging.getLogger(__name__)

# لا نسمح لمكتبة Groq بإعادة الطلب تلقائياً؛ إعادة المحاولة عند نفاد TPD
# تزيد الاستهلاك وتؤخر إيقاف العملية دون فائدة.
client = Groq(
    api_key=os.getenv("GROQ_API_KEY"),
    timeout=120.0,
    max_retries=0
)


class CompetitorRateLimitError(RuntimeError):
    """يُرفع عند بلوغ حد Groq حتى تتوقف الدفعة ولا تُحفظ نتائج ناقصة."""


def _is_rate_limit_error(exc):
    status_code = getattr(exc, "status_code", None)
    error_code = getattr(exc, "code", None)
    message = str(exc).lower()
    return (
        status_code == 429
        or error_code == "rate_limit_exceeded"
        or "rate_limit_exceeded" in message
        or "too many requests" in message
    )


def analyze_competitor(competitor):
    prompt = f"""
أنت محلل تسويق متخصص في المطاعم والسوق السعودي.

حلل المنافس التالي مقارنة بمطعم شفزار.

بيانات شفزار:
{RESTAURANT_PROFILE}

بيانات المنافس:
{competitor}

قواعد الدقة:
- استخدم البيانات المتاحة فقط.
- لا تخترع أسعاراً أو عروضاً أو فروعاً أو منشورات.
- لا تفترض القرب الجغرافي دون التحقق.
- لا تمنح التشابه أكثر من 5 عند نقص البيانات.
- ميّز بين الحقائق والافتراضات.
- إذا كانت البيانات محدودة، اكتب: تحليل أولي غير كافٍ للحكم.

أخرج التحليل بالعربية:

1. نوع المنافس: مباشر أو غير مباشر أو غير محدد.
2. مدى التشابه مع شفزار من 10.
3. نقاط القوة المعروفة.
4. المعلومات الناقصة.
5. فرصة تسويقية.
6. التوصية النهائية.

اكتب إجابة مختصرة ومكتملة.
لا تضف مقدمة أو خاتمة.
إذا لم تتوفر المعلومة، اكتب: غير متوفر.
"""

    # محاولتان للأخطاء العابرة فقط. خطأ 429 يوقف الدفعة فوراً.
    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=600
            )
            analysis = response.choices[0].message.content
            if analysis and analysis.strip():
                return analysis.strip()
            logger.warning("Empty analysis for %s", competitor.get("name"))
        except Exception as exc:
            if _is_rate_limit_error(exc):
                logger.error(
                    "Groq rate limit reached while analyzing %s; stopping refresh batch",
                    competitor.get("name")
                )
                raise CompetitorRateLimitError(
                    "GROQ_RATE_LIMIT: تم بلوغ حد Groq اليومي أو المؤقت؛ أُوقف التحديث دون حفظ نتائج جزئية."
                ) from exc

            logger.warning(
                "Analysis failed for %s, attempt %s: %s",
                competitor.get("name"), attempt + 1, exc
            )
            if attempt == 0:
                time.sleep(5)

    raise RuntimeError(
        f"تعذر تحليل المنافس: {competitor.get('name', 'غير معروف')}؛ أُوقف التحديث للحفاظ على اتساق البيانات."
    )


def analyze_all_competitors():
    competitors = get_competitors()[:20]
    if not competitors:
        return []

    # التنفيذ المتسلسل يمنع استهلاك الحصة بالتوازي، ويسمح بالتوقف فور ظهور 429.
    results = []
    for competitor in competitors:
        analysis = analyze_competitor(competitor)
        results.append({
            "name": competitor["name"],
            "analysis": analysis
        })

    return results
