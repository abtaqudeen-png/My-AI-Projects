# موقع السيرة الذاتية ومعرض الأعمال

## ماذا تعدّل
- `js/content.js`: كل النصوص والمشاريع والروابط (عربي وإنجليزي). ابحث عن كلمة TODO.
- `assets/profile.jpg`: صورتك الشخصية (اسم الملف بالضبط).
- `assets/cv.pdf`: سيرتك الذاتية (زر التحميل يشير إليه).
- `assets/projects/`: صور المشاريع، ثم ضع مسارها في `image` مثل `assets/projects/quotes.png`.
- `css/style.css`: الألوان في أول الملف (`:root`).

## تجربة محلية
افتح `index.html` في VS Code بإضافة Live Server، أو افتحه مباشرة في المتصفح.

## الرفع على GitHub Pages
1. أنشئ مستودعاً جديداً وارفع محتويات هذا المجلد.
2. Settings ثم Pages ثم Branch: main ثم Folder: / (root) ثم Save.
3. يظهر الرابط بعد دقائق. يمكنك لاحقاً ربط دومين خاص من نفس الصفحة، أو رفع المجلد كما هو على Netlify أو Cloudflare Pages.

## إضافة مشروع
انسخ كتلة `{ title, desc, tags, image, link }` داخل `projects.items` في النسختين ar وen.
