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

## Main API (all under `/api`)

- Auth: `POST /auth/login` (optional `role` selected in the UI; verified
  against the account), `GET /auth/me`
- Tickets: `POST/GET /tickets`, `GET /tickets/{id}`,
  `GET /tickets/{id}/history`, `GET /tickets/{id}/assignments`,
  `POST /tickets/{id}/accept|reject|withdraw|arrival|start|complete|cancel`,
  admin-only `POST /tickets/{id}/assign|reassign`
- Notifications: `GET /notifications`, `GET /notifications/unread-count`,
  `PATCH /notifications/{id}/read`, `POST /notifications/read-all`
- Admin: `POST /admin/users/customers|technicians|admins`,
  `GET /admin/users`, `GET /admin/users/{id}`,
  `PATCH /admin/users/{id}/status`, `PATCH /admin/users/{id}/password`,
  `GET /admin/stats`, `GET /admin/assignments`

Ticket status `new` means waiting for assignment (no eligible technician
yet); it is assigned automatically when a technician becomes available.
