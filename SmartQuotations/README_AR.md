# SmartQuotations AI
## منصة ذكية لإدارة وإنشاء عروض الأسعار

منصة متعددة الشركات تستخدم الذكاء الاصطناعي التوليدي لتحويل طلبات العملاء المكتوبة باللغة الطبيعية إلى بنود منظمة، ومطابقتها مع كتالوج منتجات الشركة، وتسهيل إنشاء عروض الأسعار ومراجعتها وإصدارها بصيغة PDF.

**رابط التجربة المباشرة:** [SmartQuotations AI](https://smartquotations.abtaqudeen.workers.dev/)

## صور النظام

![لقطة النظام الأولى](docs/screenshots/sq1.png)

![لقطة النظام الثانية](docs/screenshots/sq2.png)

![لقطة النظام الثالثة](docs/screenshots/sq3.png)

## المميزات الرئيسية

- استخراج بنود عروض الأسعار تلقائياً باستخدام الذكاء الاصطناعي.
- مطابقة البنود المستخرجة مع منتجات الشركة.
- إدارة الشركات والمنتجات وعروض الأسعار.
- دعم تعدد الشركات والمستخدمين.
- إدارة الصلاحيات والأدوار.
- مراجعة البنود قبل اعتماد العرض.
- إنشاء مستندات عروض الأسعار بصيغة PDF.
- دعم العملات: الريال السعودي واليمني والدولار الأمريكي.
- حساب الضرائب والخصومات والإجماليات.

## التقنيات المستخدمة

| المجال | التقنية |
|---|---|
| الواجهة الأمامية | React 19 وVite 8 |
| تصميم الواجهة | CSS وLucide React |
| الخادم الخلفي | Python وFastAPI |
| قاعدة البيانات | Supabase |
| المصادقة | Supabase Auth |
| الذكاء الاصطناعي | Groq API |
| نموذج الذكاء الاصطناعي | GPT-OSS-20B |
| إنشاء PDF | html2pdf.js |
| النشر | Cloudflare Workers |

## كيف يعمل النظام؟

1. يدخل المستخدم طلب العميل باللغة الطبيعية.
2. يتحقق الخادم من هوية المستخدم.
3. يتحقق من عضويته وصلاحياته داخل الشركة.
4. يجلب المنتجات النشطة من كتالوج الشركة.
5. يحلل الذكاء الاصطناعي الطلب ويستخرج البنود.
6. تتم مطابقة البنود مع المنتجات والتحقق من البيانات والأسعار.
7. يراجع المستخدم البنود ويعتمدها.
8. يحفظ النظام عرض السعر وينشئ مستند PDF.

## تشغيل المشروع محلياً

### المتطلبات

- Node.js وnpm.
- Python 3.13 أو أحدث.
- حساب Supabase.
- مفتاح Groq API.

### 1. تنزيل المشروع

```bash
git clone https://github.com/abtaqudeen-png/My-AI-Projects.git
cd My-AI-Projects/SmartQuotations
```

### 2. تثبيت مكتبات الواجهة

```bash
npm install
```

### 3. إعداد متغيرات البيئة

أنشئ ملف `.env` في المجلد الرئيسي:

```env
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_PUBLISHABLE_KEY=your_supabase_publishable_key
VITE_API_BASE_URL=http://127.0.0.1:8000

SUPABASE_URL=your_supabase_url
SUPABASE_PUBLISHABLE_KEY=your_supabase_publishable_key

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

لا ترفع ملف `.env` أو مفاتيح الخدمات السرية إلى GitHub.

### 4. تشغيل الواجهة الأمامية

```bash
npm run dev
```

الرابط المحلي:

`http://localhost:5173`

### 5. تشغيل الخادم الخلفي

افتح نافذة PowerShell ثانية:

```powershell
cd backend

python -m venv .venv

.venv\Scripts\activate

pip install -r requirements-local.txt

uvicorn main:app --reload --port 8000
```

رابط الخادم:

`http://127.0.0.1:8000`

توثيق API:

`http://127.0.0.1:8000/docs`

## هيكل المشروع

```text
SmartQuotations/
|
+-- backend/
|   +-- routers/
|   +-- services/
|   +-- main.py
|   +-- config.py
|
+-- src/
|   +-- components/
|   +-- pages/
|   +-- services/
|   +-- hooks/
|   +-- layouts/
|   +-- lib/
|
+-- public/
+-- docs/
|   +-- screenshots/
|
+-- package.json
+-- index.html
+-- README.md
+-- README_AR.md
```

## الأمان

- المصادقة باستخدام Supabase.
- التحقق من عضوية المستخدم في الشركة.
- التحقق من صلاحيات الأدوار.
- استخدام متغيرات البيئة لحفظ مفاتيح الخدمات.
- عدم تضمين المفاتيح السرية في كود الواجهة.

## المطور

**تقي الدين عبدالله محمد سعيد**

AI Automation Engineer | AI Application Developer

GitHub: [abtaqudeen-png](https://github.com/abtaqudeen-png)

---

*SmartQuotations AI — تحويل طلبات العملاء إلى عروض أسعار احترافية باستخدام الذكاء الاصطناعي.*