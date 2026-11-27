
import os
from dotenv import load_dotenv
from groq import Groq
from database.restaurant_profile import RESTAURANT_PROFILE


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY"),
    timeout=120.0,
    max_retries=2
)


def analyze_trend(trend_name, platform, audience, selected_trend=None):
    # Use the live trend payload supplied by the Trends page.
    # Never load or substitute static records from research/trends_data.py.
    trend_data = selected_trend

    if not trend_data:
        trend_data = {
            "hashtag": trend_name,
            "platform": platform,
            "posts": None,
            "views": None,
            "category": "غير معروفة"
        }

    prompt = f"""
أنت محلل تسويق رقمي متخصص في السوق السعودي.

بيانات المطعم:
{RESTAURANT_PROFILE}

بيانات الترند:
{trend_data}

الجمهور المستهدف:
{audience}

قواعد إلزامية:
- استخدم بيانات الترند المرفقة كما هي، وميّز بين البيانات الحية والبيانات المحلية الاحتياطية.
- لا تخترع وصفاً أو طبيعة أو محتوى للترند.
- لا تستنتج أن الهاشتاق يتضمن تحديات أو فيديوهات أو سلوكاً معيناً دون معلومات.
- إذا لم تتوفر معلومات عن محتوى الترند، اكتب: طبيعة الترند غير متحققة.
- ميّز بين البيانات المسجلة والاستنتاجات والاقتراحات.
- لا تخترع منتجات أو مكونات أو خدمات أو فروعاً.
- لا تفترض إمكانية زيارة المطعم أو الطلب أو المشاركة في نشاط داخله.
- لا تقترح عروضاً أو خصومات أو جوائز معتمدة.
- اكتب اسم المطعم دائماً: شفزار.
- لا تمنح موثوقية مرتفعة لبيانات الاختبار.
- إذا كانت المعلومات غير كافية، اخفض درجات التقييم وصرّح بالقيود.

أخرج تحليلاً مختصراً بالعربية، لا يتجاوز 180 كلمة، ويشمل:

1. بيانات الترند المتاحة.
2. مدى ملاءمته للمطعم.
3. ملاءمة الجمهور والموقع.
4. فكرة تسويقية واحدة آمنة، مع توضيح ما يحتاج تحققاً أو موافقة.
5. سيناريو من 3 مشاهد، دون افتراض منتجات أو تجهيزات غير مؤكدة.
6. درجات من 10 للمعايير الخمسة:
   - ملاءمة النشاط.
   - الملاءمة الجغرافية.
   - ملاءمة الجمهور.
   - سهولة التنفيذ.
   - موثوقية المعلومات.

احسب المتوسط الحسابي بدقة.

التوصية حسب المتوسط:
8 إلى 10: فرصة قوية.
5 إلى أقل من 8: فرصة متوسطة.
أقل من 5: غير مناسبة.

لا ترفع الدرجات لمجرد أن الهاشتاق يحتوي على اسم الرياض.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


def analyze_all_trends(audience, trends=None):
    # Bulk analysis must receive live trend records from its caller.
    trends = trends or []
    results = []

    for trend in trends:
        analysis = analyze_trend(
            trend_name=trend["hashtag"],
            platform=trend["platform"],
            audience=audience
        )

        results.append({
            "hashtag": trend["hashtag"],
            "posts": trend["posts"],
            "views": trend["views"],
            "analysis": analysis
        })

    return results