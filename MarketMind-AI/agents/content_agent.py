
import os
from dotenv import load_dotenv
from groq import Groq

from database.restaurant_profile import RESTAURANT_PROFILE
import json

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY"),
    timeout=120.0,
    max_retries=2
)


def generate_content(content_type, campaign_goal, audience):

    prompt = f"""
أنت خبير تسويق وصناعة محتوى للمطاعم في السوق السعودي.

بيانات المطعم:
{RESTAURANT_PROFILE}

المطلوب:
- نوع المحتوى: {content_type}
- الهدف التسويقي: {campaign_goal}
- الجمهور المستهدف: {audience}

قواعد العمل:
- اكتب باللغة العربية بأسلوب سعودي احترافي وجذاب.
- التزم بمنتجات المطعم الموجودة في بياناته فقط.
- لا تخترع أسعاراً أو خصومات أو عروضاً.
- لا تفترض وجود فروع أو خدمات غير مذكورة.
- اجعل المحتوى مناسباً لمنصة إنستغرام.
- اجعل النص مختصراً وقابلاً للنشر بعد المراجعة.
- لا تضف معلومات غير مؤكدة.
- لا تستخدم عبارات مثل الأفضل أو الأرخص دون دليل.
- لا تفترض وجود تطبيق أو خدمة توصيل أو استقبال طلبات.
- لا تطلب زيارة المطعم إلا إذا كانت معلومات الفرع مؤكدة.
- لا تخترع وصفاً للمنتجات مثل المقرمشة أو الطازجة دون معلومات.
- اجعل الدعوة لاتخاذ إجراء عامة إذا لم تتوفر قنوات التواصل.
- لا تكرر معلومات المطعم بصورة مبالغ فيها.
- انسخ اسم المطعم حرفياً من بيانات RESTAURANT_PROFILE.
- لا تغير الاسم أو تكتب اسماً مشابهاً له.
- لا تضف أي منتج أو مكوّن أو وصف غير موجود في بيانات المطعم.
- لا تستخدم ادعاءات الجودة أو الأسعار كحقائق مثبتة دون دليل.
- إذا كانت المعلومات غير كافية، اكتب محتوى عاماً آمناً بدلاً من التخمين.

أنشئ المحتوى بالتنسيق التالي:

1. عنوان جذاب.
2. النص التسويقي.
3. دعوة لاتخاذ إجراء (CTA).
4. الهاشتاقات المناسبة.

الحد الأقصى 100 كلمة.
لا تضف مقدمة أو شرحاً خارج المطلوب.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.7
    )

    content = response.choices[0].message.content

    content = content.replace("شفافا", RESTAURANT_PROFILE["name"])
    content = content.replace("شفاف", RESTAURANT_PROFILE["name"])

    return content


def generate_auto_content(previous_posts=None, trends=None, competitors=None):

    previous_posts = previous_posts or []
    trends = trends or []
    competitors = competitors or []

    prompt = f"""
أنت وكيل تسويق ذكي متخصص في تسويق المطاعم بالسوق السعودي.

بيانات المطعم:
{json.dumps(RESTAURANT_PROFILE, ensure_ascii=False)}

المنشورات السابقة:
{json.dumps(previous_posts, ensure_ascii=False)}

الترندات المتاحة:
{json.dumps(trends, ensure_ascii=False)}

المنافسون:
{json.dumps(competitors, ensure_ascii=False)}

مهمتك:
1. اختر بنفسك فكرة تسويقية مناسبة للمطعم.
2. حدد نوع المحتوى والهدف التسويقي والجمهور.
3. اختر المنصة المناسبة، واجعل Instagram الخيار الافتراضي.
4. استفد من الترندات والمنافسين عند توفر بيانات مفيدة.
5. تجنب تكرار أفكار المنشورات السابقة.
6. لا تخترع أسعاراً أو عروضاً أو منتجات أو معلومات غير مؤكدة.
7. اكتب بأسلوب سعودي احترافي وجذاب.
8. اجعل المحتوى مختصراً وقابلاً للنشر بعد المراجعة.

أعد النتيجة بصيغة JSON فقط، وفق الحقول التالية:

{{
    "content_type": "نوع المحتوى",
    "campaign_goal": "الهدف التسويقي",
    "audience": "الجمهور المستهدف",
    "platform": "Instagram",
    "title": "عنوان المحتوى",
    "content": "النص التسويقي",
    "cta": "دعوة لاتخاذ إجراء",
    "hashtags": ["هاشتاق1", "هاشتاق2"]
}}

لا تضف أي شرح خارج JSON.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.8
    )

    result = response.choices[0].message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "").replace("```", "").strip()

    data = json.loads(result)

    required_fields = [
        "content_type",
        "campaign_goal",
        "audience",
        "platform",
        "title",
        "content",
        "cta",
        "hashtags"
    ]

    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required content field: {field}")

    
    # التحقق من اسم المطعم وتصحيح أي تحريف
    
    # تصحيح اسم المطعم في جميع الحقول
    for field in ["title", "content", "cta"]:
        data[field] = data[field].replace(
            "شيفزار", RESTAURANT_PROFILE["name"]
        )

    # حذف الادعاءات والخدمات غير المؤكدة
    forbidden_phrases = [
        "طازجة", "طازج",
        "مقرمشة", "مقرمش",
        "معطرة", "معطر",
        "مطهوة على الطريقة السعودية",
        "أسعار مناسبة", "سعر مناسب",
        "جودة عالية",
        "لا تقاوم", "لا تُقاوم",
        "احجزوا موقعكم", "احجز موقعك",
        "احجزوا الآن", "احجز الآن",
        "حجز ميسر", "حجز ميسّر",
        "عبر تطبيقنا", "عبر التطبيق",
        "اطلبوا عبر التطبيق",
        "زورونا اليوم", "زورونا",
        "اطلبوا الآن",
        "الأفضل", "الأرخص"
    ]

    for phrase in forbidden_phrases:
        for field in ["title", "content", "cta"]:
            data[field] = data[field].replace(phrase, "")

    # تصحيح اسم المطعم داخل الهاشتاقات
    data["hashtags"] = [
        tag.replace("شيفزار", RESTAURANT_PROFILE["name"])
        for tag in data["hashtags"]
    ]



    # مرحلة التحرير والمراجعة اللغوية والتسويقية
    review_prompt = f"""
أنت محرر لغوي وتسويقي محترف متخصص في المحتوى السعودي.

راجع المحتوى التالي وأعد كتابته بصورة احترافية:

{json.dumps(data, ensure_ascii=False)}

المطلوب:

1. تصحيح اسم المطعم إلى: شفزار.
2. تصحيح الأخطاء الإملائية والنحوية.
3. إعادة صياغة الجمل الناقصة أو غير المفهومة.
4. حذف الادعاءات غير المؤكدة وإعادة صياغة الجملة كاملة بدلاً من حذف كلمة منها.
5. حذف أي افتراض عن الأسعار أو العروض أو التوصيل أو التطبيقات أو الحجوزات.
6. استخدام المنتجات الموجودة في بيانات المطعم فقط.
7. الحفاظ على الفكرة والهدف التسويقي الأصليين.
8. تنظيم المحتوى إلى عنوان ونص تسويقي ودعوة عامة وهاشتاقات.
9. جعل النص جذاباً ومختصراً ومناسباً لإنستغرام.
10. التأكد من أن جميع الجمل مكتملة وسليمة.

10. استخدم أسماء المنتجات فقط: برجر، شاورما، وجبات دجاج، بطاطس، حلويات، مشروبات.
11. ممنوع اختراع أي وصف حسي أو تقييمي للمنتجات.
12. لا تستخدم عبارات مبالغاً فيها أو غير طبيعية مثل طعم المستقبل.
13. لا تكرر العنوان في بداية النص التسويقي.
14. اجعل الهاشتاقات مرتبطة فعلياً بالمطعم ومنتجاته وموقعه.
15. لا تستخدم هاشتاقات غريبة أو غير مفهومة.
16. اجعل الدعوة لاتخاذ إجراء عامة دون افتراض خدمات غير مؤكدة.


أعد JSON صالحاً فقط بهذه الحقول:
content_type, campaign_goal, audience, platform, title, content, cta, hashtags

لا تضف أي شرح خارج JSON.
"""

    review_response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": review_prompt}
        ],
        temperature=0.3
    )

    reviewed_text = review_response.choices[0].message.content.strip()

    if reviewed_text.startswith("```"):
        reviewed_text = reviewed_text.replace("```json", "").replace("```", "").strip()

    reviewed_data = json.loads(reviewed_text)

    for field in required_fields:
        if field not in reviewed_data:
            raise ValueError(f"Missing reviewed field: {field}")

    data = reviewed_data

    # تثبيت اسم المطعم
    data["title"] = data["title"].replace("شيفزار", "شفزار")
    data["content"] = data["content"].replace("شيفزار", "شفزار")
    data["cta"] = data["cta"].replace("شيفزار", "شفزار")



    # تركيب المحتوى النهائي
    full_content = (
        f"{data['title'].strip()}\n\n"
        f"{data['content'].strip()}\n\n"
        f"{data['cta'].strip()}\n\n"
        + " ".join(data["hashtags"])
    )

    data["content"] = full_content

    return data








def analyze_image_and_generate_content(image_bytes, mime_type="image/jpeg", platform="Instagram"):
    """Analyze a real uploaded image with Groq Vision and draft safe Shefzar copy."""
    import base64

    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("GROQ_API_KEY is not configured")

    if mime_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise ValueError("Unsupported image format")

    encoded = base64.b64encode(image_bytes).decode("ascii")
    image_data_url = f"data:{mime_type};base64,{encoded}"

    prompt = f"""
أنت محلل صور ومحرر تسويقي لمطعم شفزار في السوق السعودي.

بيانات المطعم المعتمدة:
{json.dumps(RESTAURANT_PROFILE, ensure_ascii=False)}

حلّل الصورة المرفقة بصرياً ثم اكتب مسودة تسويقية مناسبة لمنصة {platform}.
أعد JSON صالحاً فقط بهذه الحقول:
image_observation, content_type, title, content, cta, hashtags

قواعد صارمة:
- اذكر فقط ما يمكن ملاحظته بوضوح في الصورة.
- لا تخمّن مكونات الطعام أو الحشوات أو الصلصات أو طريقة التحضير.
- لا تنسب المنتج إلى شفزار إلا إذا كان ذلك واضحاً من سياق المستخدم أو هوية الصورة؛ وإلا صغ النص دون ادعاء غير مثبت.
- استخدم أسماء المنتجات المعتمدة في بيانات المطعم فقط.
- لا تخترع أسعاراً أو عروضاً أو فروعاً أو خدمات توصيل أو حجوزات.
- لا تضف وصفاً حسياً مثل طازج أو مقرمش ما لم يكن مثبتاً.
- اكتب بالعربية السعودية المهنية وباختصار.
- اجعل المخرجات مسودة للمراجعة، ولا تتخذ أي إجراء نشر.
- إذا لم تكن الصورة لطعام أو منتج مناسب للمطعم، وضّح ذلك في image_observation واجعل النص عاماً وآمناً.
- hashtags يجب أن تكون قائمة JSON من السلاسل النصية.
"""
    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_data_url}}
            ]
        }],
        temperature=0.35,
        max_completion_tokens=1200,
        response_format={"type": "json_object"}
    )

    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)
    required = ["image_observation", "content_type", "title", "content", "cta", "hashtags"]
    for field in required:
        if field not in data:
            raise ValueError(f"Missing image analysis field: {field}")

    if not isinstance(data["hashtags"], list):
        data["hashtags"] = []

    full_text = (
        f"{str(data['title']).strip()}\n\n"
        f"{str(data['content']).strip()}\n\n"
        f"{str(data['cta']).strip()}\n\n"
        + " ".join(str(tag) for tag in data["hashtags"])
    ).strip()

    return {
        "image_observation": str(data["image_observation"]).strip(),
        "content_type": str(data["content_type"]).strip() or "منشور من صورة",
        "platform": platform,
        "content_text": full_text
    }
