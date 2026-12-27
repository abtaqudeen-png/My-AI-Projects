# Smart Maintenance Center — مركز الصيانة الذكي

نظام إدارة بلاغات صيانة المباني السكنية بثلاثة أدوار: مدير (`admin`)،
فني (`technician`)، عميل (`customer`).

- **Backend:** FastAPI + SQLAlchemy + SQLite + Alembic + JWT (`backend/`)
- **Frontend:** React + Vite + TypeScript (`frontend/`) — واجهة عربية RTL
  كاملة متجاوبة مع الهاتف والحاسوب.

## لماذا React + Vite + TypeScript؟

- React مناسب لواجهة لوحات تحكم تفاعلية بثلاثة أدوار وصفحات متعددة
  (بلاغات، إشعارات، إدارة مستخدمين) دون إعادة تحميل الصفحة.
- Vite يعطي خادم تطوير سريعًا مع تمرير (proxy) لطلبات `/api` إلى FastAPI
  محليًا، وبناءً إنتاجيًا ثابتًا (`dist/`) يمكن استضافته في أي مكان.
- TypeScript يجعل أنواع البيانات في الواجهة مطابقة لمخططات
  (schemas) الباك إند، فيُكتشف أي اختلاف في أسماء الحقول وقت البناء.
- لا توجد بيانات تجريبية ثابتة في الواجهة؛ كل ما يُعرض يأتي من API حقيقي،
  والصلاحيات يفرضها الباك إند (الواجهة تخفي ما لا يخص الدور فقط).

## تشغيل الباك إند محليًا

```bash
cd Smart-Maintenance-Center
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # ثم ضع SECRET_KEY حقيقيًا في .env
# توليد مفتاح: python -c "import secrets; print(secrets.token_urlsafe(48))"

cd backend
alembic upgrade head               # إنشاء/ترحيل قاعدة البيانات
python create_admin.py             # إنشاء أول حساب مدير
uvicorn app.main:app --reload      # http://127.0.0.1:8000  (التوثيق في /docs)
```

`SECRET_KEY` بلا قيمة افتراضية في الكود ويجب توفيره عبر `.env`
(مستثنى من Git) أو متغيرات البيئة؛ لا ترفع مفتاحًا حقيقيًا أبدًا.
قاعدة البيانات الافتراضية `data/smart_maintenance.db` في جذر المشروع،
ويمكن تغييرها بـ `DATABASE_URL`. أصول CORS للواجهة قابلة للضبط عبر
`CORS_ORIGINS` (مفصولة بفواصل، والافتراضي منافذ Vite المحلية).

`python create_admin.py` تفاعلي: يطلب اسم المستخدم والاسم الكامل
وكلمة مرور (12–128 حرفًا) مع تأكيدها، ويعمل مرة واحدة فقط لإنشاء
أول مدير — إذا وُجد مدير أصلًا يرفض الإعداد. بعدها ينشئ المدير
حسابات العملاء والفنيين والمديرين من الواجهة أو API الإدارة.

### متغيرات بيئة الباك إند

| المتغير | مطلوب؟ | الافتراضي / الوصف |
| --- | --- | --- |
| `SECRET_KEY` | نعم | بلا افتراضي؛ 32 حرفًا على الأقل، لتوقيع JWT |
| `DATABASE_URL` | لا | `sqlite:///.../data/smart_maintenance.db` في جذر المشروع |
| `CORS_ORIGINS` | لا | `http://localhost:5173,http://127.0.0.1:5173` (مفصولة بفواصل) |
| `DEBUG` | لا | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | لا | `30` |
| `ALGORITHM` | لا | `HS256` |
| `ENVIRONMENT` | لا | `development` |
| `APP_NAME` / `APP_VERSION` | لا | `Smart Maintenance Center` / `1.0.0` |
| `AI_ENABLED` / `AI_PROVIDER` | لا | `false` / فارغ — مفاتيح محجوزة للمساعد الذكي (انظر أدناه) |

متغير الفرونت إند الوحيد هو `VITE_API_BASE_URL` (انظر قسم الفرونت إند).

## تشغيل الفرونت إند

يتطلب Node.js حديثًا (تم التحقق بـ Node 24) وnpm. شغّل الباك إند أولًا
على المنفذ 8000، ثم:

```bash
cd Smart-Maintenance-Center/frontend
npm install        # تثبيت الحزم
npm run dev        # خادم التطوير: http://127.0.0.1:5173
```

أثناء التطوير المحلي لا حاجة لأي إعداد إضافي: الواجهة تطلب مسارات
`/api` النسبية وVite يمرّرها إلى `http://127.0.0.1:8000`
(انظر `vite.config.ts`)، فلا مشاكل CORS.

### متغير عنوان API

عند نشر الواجهة على نطاق مختلف عن الباك إند، انسخ
`frontend/.env.example` إلى `frontend/.env` وضع عنوان الباك إند
(الأصل فقط دون `/api`):

```bash
VITE_API_BASE_URL=https://api.example.com
```

ولا تنسَ إضافة نطاق الواجهة المنشورة إلى `CORS_ORIGINS` في الباك إند.
ملف `.env` المحلي مستثنى من Git.

### البناء الإنتاجي والمعاينة

```bash
cd Smart-Maintenance-Center/frontend
npm run build      # فحص TypeScript ثم بناء dist/
npm run preview    # معاينة البناء محليًا: http://127.0.0.1:4173
```

`dist/` ناتج ثابت يمكن استضافته على أي خادم ملفات ثابتة؛ عندها يجب
ضبط `VITE_API_BASE_URL` قبل البناء (أو تقديم الواجهة والـAPI من
الأصل نفسه)، وضبط إعادة توجيه المسارات (SPA fallback) إلى
`index.html` حتى تعمل روابط مثل `/admin/tickets` عند التحديث المباشر.

## اختبارات الباك إند

```bash
cd backend
python -m pytest -q
```

الاختبارات تستخدم قاعدة بيانات في الذاكرة ومفتاحًا خاصًا بالاختبار في
`tests/conftest.py`؛ لا حاجة لملف `.env`.

## واجهة الاستخدام

- صفحة دخول موحدة بعنوان «تسجيل الدخول إلى مركز الصيانة الذكي» مع
  اختيار إلزامي لنوع الدخول (عميل/فني/مدير) قبل اسم المستخدم وكلمة
  المرور؛ الباك إند يتحقق من تطابق الدور مع الحساب.
- **العميل:** لوحة، إنشاء بلاغ، قائمة بلاغاته وتفاصيلها وسجل حالاتها
  وإسناداتها، معرفة الفني المسند، إلغاء مع سبب (لا إلغاء للمكتمل
  أو الملغى)، إشعارات مع تحديد مقروء.
- **الفني:** لوحة، بلاغاته المسندة وتفاصيلها، قبول/رفض بسبب، تحديد
  موعد وصول مستقبلي، بدء/إنهاء، اعتذار بسبب حتى بعد بدء العمل،
  سجل بلاغاته، إشعارات.
- **المدير:** لوحة وإحصائيات من `admin/stats`، إدارة العملاء
  والفنيين والمديرين (إنشاء، تفعيل/تعطيل، إعادة تعيين كلمة مرور)،
  كل البلاغات مع الإسناد اليدوي وإعادة الإسناد والإلغاء، سجل
  الإسنادات/الرفض/الاعتذار، إشعارات.
- حالات البلاغ والإسناد والخطورة والأولوية تُعرض مترجمة إلى العربية
  دون تغيير قيم API، ورسائل النجاح والخطأ عربية وتعكس نتيجة الخادم
  الفعلية، وانتهاء الجلسة (401) يعيد إلى صفحة الدخول برسالة عربية.

## دورة إنشاء طلب الصيانة (قواعد نظام، ليست ذكاءً اصطناعيًا)

- العميل يكتب وصف المشكلة فقط، يدويًا أو عبر المحادثة الموجهة. لا يختار
  نوع العطل ولا الخطورة ولا الأولوية، ولا يدخل رقم المبنى أو الشقة:
  المبنى والشقة يدخلهما المدير عند إنشاء حساب العميل ويُحفظان في حسابه،
  ويستخرجهما النظام من جلسة المصادقة عند إنشاء الطلب. إرسال العميل
  لأيٍّ من هذه الحقول مرفوض من الـAPI ‏(422).
- محرك تحليل بقواعد نظام صريحة (`backend/app/services/analysis_service.py`،
  وليس AI ولا ML) يصنّف النوع من الأنواع المعتمدة (السباكة، الكهرباء،
  التكييف، النجارة، الدهانات، المصاعد، الأعمال المدنية والإنشائية، أخرى)،
  ويستخرج موقع العطل ووقت البداية إن ذُكرا صراحة دون تخمين، ويحدد
  الخطورة (Low/Medium/High/Critical) بقواعد سلامة محافظة لا تخفض
  الخطورة أبدًا؛ الأولوية مربوطة بها (Low→Low، Medium→Normal،
  High→High، Critical→Urgent). العقد (`TicketAnalyzer`) قابل لاستبداله
  لاحقًا بمحرك ذكاء اصطناعي دون كسر الـAPI.
- قبل الإرسال يرى العميل ملخصًا موحدًا (الوصف، النوع، الموقع، المبنى
  والشقة للعرض فقط، الخطورة، الأولوية) ويضغط «إرسال طلب الصيانة»؛
  لا يُنشأ طلب عادي قبل التأكيد، ويمكنه تعديل الوصف وإعادة التحليل.
- المحادثة الموجهة (`POST /tickets/conversation`) تعمل بقواعد النظام
  أيضًا: تستخرج ما ذُكر، وتسأل سؤالًا واحدًا فقط عند غموض نوع العطل،
  ولا تكرر سؤال معلومة مذكورة. المساعد الذكي بالذكاء الاصطناعي نفسه
  ما يزال معطلًا (`/ai/status` يعيد `enabled: false`).
- الحالات الحرجة (غاز، حريق، شرر/صعق، فيضان، مصعد عالق بأشخاص، خطر
  إنشائي) تُصعّد فورًا عند التحليل دون انتظار تأكيد: تُعرض تعليمات
  سلامة ثابتة معتمدة مسبقًا من الكود، ويُسجل حدث في `emergency_events`
  ويُشعر المديرون، دون إنشاء طلب عادي نيابة عن العميل. عند تأكيده
  يُنشأ الطلب لكنه يتجاوز الإسناد العادي للفنيين ويبقى بيد الإدارة.
- حدود صريحة: القواعد كلمات مفتاحية عربية، فقد تخطئ في صياغات غير
  مألوفة أو لهجات؛ النوع غير المعروف يبقى «أخرى» مع سؤال توضيحي واحد.
  حساب العميل التجريبي مبنى 1 شقة 101.


## Main API (all under `/api`)

- Auth: `POST /auth/login` (optional `role` selected in the UI; verified
  against the account), `GET /auth/me`
- Tickets: `POST /tickets/analyze` (review summary, no ticket created;
  critical cases escalate immediately), `POST /tickets/conversation`
  (guided rule-based conversation), `POST /tickets` (description +
  `confirmed: true` only), `GET /tickets`, `GET /tickets/{id}`,
  `GET /tickets/{id}/history`, `GET /tickets/{id}/assignments`,
  `POST /tickets/{id}/accept|reject|withdraw|arrival|start|complete|cancel`,
  admin-only `POST /tickets/{id}/assign|reassign`
- Notifications: `GET /notifications`, `GET /notifications/unread-count`,
  `PATCH /notifications/{id}/read`, `POST /notifications/read-all`
- Admin: `POST /admin/users/customers` (requires building/apartment),
  `POST /admin/users/technicians|admins`, `GET /admin/emergencies`,
  `GET /admin/users`, `GET /admin/users/{id}`,
  `PATCH /admin/users/{id}/status`, `PATCH /admin/users/{id}/password`,
  `GET /admin/stats`, `GET /admin/assignments`
- AI (reserved, disabled): `GET /ai/status`, customer-only
  `POST /ai/chat` (currently `501` until a provider is enabled)

Ticket status `new` means waiting for assignment (no eligible technician
yet); it is assigned automatically when a technician becomes available.

## الفصل بين الأدوار والسجلات

الحماية مفروضة في الباك إند لا في إخفاء الواجهة، ومغطاة باختبارات
`backend/tests/test_isolation.py`:

- المدير وحده يدير الحسابات ويرى كل البلاغات والإحصائيات وسجل
  الإسنادات؛ العميل والفني يُرفضان (403) من كل مسارات `/admin`.
- العميل يرى بلاغاته وإشعاراته فقط؛ بلاغ عميل آخر أو إشعاره غير
  موجود بالنسبة له (404) في العرض والتاريخ والإسنادات والإلغاء
  وتحديد المقروء.
- الفني يرى البلاغات المسندة إليه حاليًا فقط، ولا يستطيع قبول أو
  رفض أو الاعتذار عن أو بدء أو إنهاء بلاغ فني آخر (404).
- تسجيل الدخول يتحقق في الباك إند من تطابق نوع الحساب المختار مع
  دور الحساب الفعلي.

## أماكن الذكاء الاصطناعي المحجوزة (غير مفعّلة بعد)

لا يوجد مزوّد ذكاء اصطناعي ولا مفتاح API ولا وكيل صوتي حاليًا، لكن
أماكن التوصيل محجوزة حتى لا يُعاد العمل من جديد عند إضافته:

- **الباك إند:** حزمة `backend/app/ai/` فيها العقد
  (`schemas.py`: `AiStatusResponse`/`AiChatRequest`/`AiChatResponse`)،
  وبروتوكول الخدمة والتنفيذ المعطّل الصريح (`service.py`:
  `AiAssistantService`/`DisabledAiAssistant`/`get_ai_service()`)،
  والمسارات (`router.py`): `GET /api/ai/status` لأي مستخدم مسجل
  يعيد `enabled: false` حاليًا، و`POST /api/ai/chat` للعملاء فقط
  يعيد `501` برسالة عربية صادقة بدل أي رد مختلق.
- **قاعدة البيانات:** جدولا `ai_conversations` و`ai_messages`
  (نموذج `backend/app/models/ai_conversation.py` ومايغريشن
  `a7c1e9f4b2d6`)؛ كل محادثة ملك عميل واحد (`customer_id`) ويمكن
  ربطها اختياريًا ببلاغ من بلاغاته (`ticket_id`)، وكل قراءة/كتابة
  مستقبلية يجب أن تُقيّد بمعرف العميل المسجل مثل البلاغات تمامًا.
- **الواجهة:** صفحة «المساعد الذكي» للعميل فقط على
  `/customer/assistant` (`frontend/src/pages/AiAssistant.tsx`) بهيكل
  محادثة جاهز وحقل إرسال معطّل ما دام المساعد غير مفعّل، ونقطتا
  التوصيل `api.aiStatus()`/`api.aiChat()` في `frontend/src/lib/api.ts`.
- **الإعدادات:** `AI_ENABLED=false` و`AI_PROVIDER=` في `.env`
  (انظر `.env.example`)؛ مفتاح المزوّد مستقبلًا من متغيرات البيئة
  فقط ولا يُرفع إلى Git أبدًا.

لتفعيله لاحقًا: نفّذ مزوّدًا يطابق `AiAssistantService` في
`backend/app/ai/service.py` يحفظ الرسائل في الجدولين مقيدة بالعميل،
وأعده من `get_ai_service()` عند ضبط `AI_ENABLED=true` واسم المزوّد —
دون تغيير عقد المسارات أو الواجهة.

## النشر على Vercel (عرض تجريبي)

المشروع مهيأ للنشر من مجلد `Smart-Maintenance-Center/` كجذر (Root
Directory) في Vercel: الواجهة تُبنى إلى `frontend/dist` وتُقدَّم
ثابتة، وطلبات `/api/*` تذهب إلى دالة Python في `api/index.py`
تشغّل تطبيق FastAPI نفسه (انظر `vercel.json`).

متغيرات البيئة المطلوبة في Vercel:

| المتغير | القيمة |
| --- | --- |
| `SECRET_KEY` | مفتاح مولّد (32 حرفًا على الأقل)، لا يُرفع إلى Git |
| `DEMO_MODE` | `true` للعرض التجريبي |

قاعدة البيانات على Vercel هي SQLite في `/tmp`، وهي **مؤقتة**:
تُفقد البيانات عند إعادة تشغيل الدالة (cold start). لذلك عند
`DEMO_MODE=true` تُبذر تلقائيًا حسابات تجريبية وبلاغ تجريبي عند كل
بدء بارد:

| الدور | اسم المستخدم | كلمة المرور |
| --- | --- | --- |
| مدير | `admin` | `Admin@123456` |
| فني | `technician` | `Tech@123456` |
| عميل | `customer` | `Customer@123456` |

تظهر في صفحة الدخول أزرار دخول بنقرة واحدة للأدوار الثلاثة ما دام
`DEMO_MODE=true`، ويعيد البذر عند كل بدء بارد إصلاح كلمات مرور
الحسابات التجريبية وأدوارها وحالتها إن تغيّرت، حتى لا يُقفل العرض
خارج أي دور. جلسة العرض تدوم 12 ساعة لتسهيل تبديل الحسابات أثناء
العرض، بينما يبقى انتهاء الجلسة في التشغيل الحقيقي كما هو مضبوط
بـ `ACCESS_TOKEN_EXPIRE_MINUTES`.

هذه بيانات عرض فقط، لا تصلح لبيانات حقيقية: البلاغات والحسابات
المنشأة يدويًا تُفقد عند إعادة التشغيل البارد. للتشغيل الدائم
يلزم قاعدة بيانات خارجية دائمة عبر `DATABASE_URL` (يدعم المشروع
روابط `postgres://` و`postgresql://` من Neon/Supabase/Vercel
Postgres بمشغّل psycopg) وإيقاف `DEMO_MODE` وإنشاء المدير بـ
`create_admin.py`. عند ضبط `DATABASE_URL` على Vercel تبقى البيانات
بعد إعادة التشغيل البارد، ويجب عندها إيقاف `DEMO_MODE` حتى لا
تُعاد كتابة حسابات العرض فوق بيانات حقيقية.
