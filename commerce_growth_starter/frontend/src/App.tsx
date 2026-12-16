import { useEffect, useMemo, useState } from 'react'
import {
  Activity, ArrowDownLeft, ArrowUpLeft, Bell, BellRing, ChevronDown, CircleHelp,
  LayoutDashboard, LifeBuoy, Megaphone, Menu, Search, Settings, ShoppingBag,
  Sparkles, Store, Users, X, Zap, TrendingUp, MousePointerClick, Eye, MoreHorizontal,
  Plus, ExternalLink, CheckCircle2, Clock3, Filter, CalendarDays, BarChart3
} from 'lucide-react'

type Page = 'overview' | 'stores' | 'notifications' | 'campaigns' | 'analytics' | 'settings'
const navItems: {id: Page; label: string; icon: typeof LayoutDashboard}[] = [
  {id:'overview',label:'نظرة عامة',icon:LayoutDashboard},
  {id:'stores',label:'المتاجر',icon:Store},
  {id:'notifications',label:'الإشعارات الذكية',icon:BellRing},
  {id:'campaigns',label:'الحملات التسويقية',icon:Megaphone},
  {id:'analytics',label:'التحليلات والتقارير',icon:BarChart3},
  {id:'settings',label:'الإعدادات',icon:Settings},
]
const initialStores = [
  {name:'متجر نوفا',domain:'nova-store.sa',platform:'سلة',status:'متصل',visitors:'1,284',sales:'18,450 ر.س',tone:'mint'},
  {name:'عالم العطور',domain:'perfume-world.com',platform:'زد',status:'متصل',visitors:'862',sales:'12,720 ر.س',tone:'sand'},
  {name:'بيت القهوة',domain:'coffee-house.sa',platform:'تجريبي',status:'بانتظار الربط',visitors:'—',sales:'—',tone:'lavender'},
]
const notifications = [
  {title:'إشعار مشتريات حديثة',type:'إثبات اجتماعي',views:'12,840',clicks:'1,248',rate:'9.7%',status:'نشط'},
  {title:'نافذة خصم للزوار الجدد',type:'عرض ترويجي',views:'8,420',clicks:'684',rate:'8.1%',status:'نشط'},
  {title:'تنبيه المنتجات الأكثر طلباً',type:'تفاعل',views:'5,210',clicks:'392',rate:'7.5%',status:'متوقف'},
]
const campaigns = [
  {name:'عرض نهاية الأسبوع',channel:'نافذة داخل المتجر',audience:'الزوار الجدد',status:'نشطة',result:'4.8%'},
  {name:'تذكير السلة المتروكة',channel:'تجريبي — غير مرسل',audience:'عملاء السلة',status:'مسودة',result:'—'},
  {name:'العودة للتسوق',channel:'نافذة داخل المتجر',audience:'الزوار العائدون',status:'مجدولة',result:'—'},
]
const chartValues = [32,48,39,62,51,73,57,82,66,91,72,100]
const money = (v:string) => v

export default function App() {
  const [page,setPage] = useState<Page>('overview')
  const [mobileOpen,setMobileOpen] = useState(false)
  const [search,setSearch] = useState('')
  const [toast,setToast] = useState('')
  const [apiStatus,setApiStatus] = useState('جارٍ الاتصال')
  const [summary,setSummary] = useState<any>(null)
  const [stores,setStores] = useState(initialStores)
  const [modal,setModal] = useState(false)
  const [storeName,setStoreName] = useState('')
  const [storeDomain,setStoreDomain] = useState('')
  const [period,setPeriod] = useState('آخر 30 يوماً')

  useEffect(() => {
    fetch('http://127.0.0.1:8000/health')
      .then(r => r.json()).then(() => setApiStatus('متصل')).catch(() => setApiStatus('وضع العرض'))
    fetch('http://127.0.0.1:8000/api/dashboard/summary')
      .then(r => r.json()).then(setSummary).catch(() => setSummary(null))
  }, [])

  const pageTitle = navItems.find(n=>n.id===page)?.label ?? 'نظرة عامة'
  const filteredStores = useMemo(()=>stores.filter(s=>(s.name+s.domain+s.platform).toLowerCase().includes(search.toLowerCase())),[stores,search])
  const notify = (message:string) => { setToast(message); window.setTimeout(()=>setToast(''),2600) }
  const addStore = () => {
    if(!storeName.trim() || !storeDomain.trim()) return notify('أدخل اسم المتجر والنطاق أولاً')
    setStores([...stores,{name:storeName,domain:storeDomain,platform:'غير محدد',status:'بانتظار الربط',visitors:'—',sales:'—',tone:'mint'}])
    setStoreName(''); setStoreDomain(''); setModal(false); notify('تمت إضافة المتجر إلى القائمة التجريبية')
  }

  return <div className="app-shell">
    {mobileOpen && <button className="mobile-scrim" onClick={()=>setMobileOpen(false)} aria-label="إغلاق القائمة"/>}
    <aside className={`sidebar ${mobileOpen?'sidebar-open':''}`}>
      <div className="brand">
        <div className="brand-mark" aria-label="شعار مدار">
          <svg viewBox="0 0 48 48" role="img" aria-hidden="true">
            <circle cx="24" cy="24" r="13" fill="none" stroke="currentColor" strokeWidth="1.8" />
            <ellipse cx="24" cy="24" rx="21" ry="8.5" fill="none" stroke="currentColor" strokeWidth="1.5" transform="rotate(-34 24 24)" />
            <circle cx="39" cy="11" r="3.2" fill="currentColor" />
            <circle cx="24" cy="24" r="3.3" fill="currentColor" />
          </svg>
        </div>
        <div className="brand-copy"><strong>مَدار</strong><span>MADAR · SAUDI TECH</span></div>
        <button className="close-menu" onClick={()=>setMobileOpen(false)}><X size={18}/></button>
      </div>
      <div className="workspace"><div className="workspace-avatar">م</div><div><b>مساحة العمل</b><small>الحساب التجريبي</small></div><ChevronDown size={15}/></div>
      <div className="nav-label">القائمة الرئيسية</div>
      <nav>{navItems.map(item=>{const Icon=item.icon;return <button key={item.id} className={`nav-item ${page===item.id?'active':''}`} onClick={()=>{setPage(item.id);setMobileOpen(false)}}><Icon size={18}/><span>{item.label}</span>{item.id==='notifications'&&<i className="nav-dot"/>}</button>})}</nav>
      <div className="sidebar-bottom">
        <div className="help-card"><div className="help-icon"><LifeBuoy size={18}/></div><b>هل تحتاج إلى مساعدة؟</b><p>فريقنا هنا لمساعدتك في إعداد متجرك.</p><button onClick={()=>notify('سيتم تفعيل مركز المساعدة لاحقاً')}>مركز المساعدة <ArrowUpLeft size={14}/></button></div>
        <div className="profile"><div className="profile-avatar">ع</div><div><b>مدير المنصة</b><small>admin@example.com</small></div><MoreHorizontal size={18}/></div>
      </div>
    </aside>

    <main className="main-area">
      <header className="topbar">
        <div className="topbar-start"><button className="mobile-menu" onClick={()=>setMobileOpen(true)}><Menu/></button><div className="breadcrumb">مساحة العمل <span>/</span> <b>{pageTitle}</b></div></div>
        <div className="topbar-actions">
          <div className={`api-pill ${apiStatus==='متصل'?'online':''}`}><i/>{apiStatus==='متصل'?'الخادم متصل':apiStatus}</div>
          <button className="icon-button" onClick={()=>notify('لا توجد إشعارات جديدة')}><Bell size={18}/><em/></button>
          <div className="top-avatar">ع</div>
        </div>
      </header>

      <div className="content">
        <div className="welcome-row">
          <div><div className="eyebrow"><span/> الثلاثاء، 8 ديسمبر 2026</div><h1>{page==='overview'?'مرحباً بك، مدير المنصة 👋':pageTitle}</h1><p>{page==='overview'?'إليك نظرة سريعة على أداء متاجرك ونشاط حملاتك.':'تابع وأدر '+pageTitle+' من مساحة عملك.'}</p></div>
          <div className="welcome-actions"><button className="button button-light" onClick={()=>notify('سيتم تجهيز التصدير في إصدار لاحق')}><ArrowDownLeft size={16}/> تصدير التقرير</button><button className="button button-primary" onClick={()=>page==='stores'?setModal(true):notify('هذه الوظيفة ستتاح بعد ربط المتجر')}><Plus size={17}/>{page==='stores'?'إضافة متجر':'إنشاء حملة'}</button></div>
        </div>

        {page==='overview' && <Overview summary={summary} period={period} setPeriod={setPeriod} notify={notify}/>}
        {page==='stores' && <Stores stores={filteredStores} onAdd={()=>setModal(true)} search={search} setSearch={setSearch} notify={notify}/>}
        {page==='notifications' && <Notifications notify={notify}/>}
        {page==='campaigns' && <Campaigns notify={notify}/>}
        {page==='analytics' && <Analytics period={period} setPeriod={setPeriod}/>}
        {page==='settings' && <SettingsPage notify={notify}/>}
        <footer className="footer"><span>© 2026 مَدار — منصة ذكاء التجارة</span><span>نسخة تجريبية أولية <b>v0.1.0</b></span></footer>
      </div>
    </main>

    {modal && <div className="modal-backdrop" onClick={()=>setModal(false)}><div className="modal" onClick={e=>e.stopPropagation()}><div className="modal-head"><div><h3>إضافة متجر جديد</h3><p>أضف بيانات المتجر لبدء إعداد الربط.</p></div><button className="icon-button" onClick={()=>setModal(false)}><X/></button></div><label>اسم المتجر</label><input value={storeName} onChange={e=>setStoreName(e.target.value)} placeholder="مثال: متجر الأناقة"/><label>رابط المتجر أو النطاق</label><input value={storeDomain} onChange={e=>setStoreDomain(e.target.value)} placeholder="store.example.com"/><div className="modal-note"><Zap size={16}/> الإضافة هنا تجريبية ولا تنشئ اتصالاً فعلياً بالمتجر.</div><div className="modal-actions"><button className="button button-light" onClick={()=>setModal(false)}>إلغاء</button><button className="button button-primary" onClick={addStore}>إضافة المتجر</button></div></div></div>}
    {toast && <div className="toast"><CheckCircle2 size={18}/>{toast}</div>}
  </div>
}

function SectionHead({title,sub,action}:{title:string;sub:string;action?:React.ReactNode}){return <div className="section-head"><div><h2>{title}</h2><p>{sub}</p></div>{action}</div>}
function StatCard({title,value,change,icon,positive=true,note}:{title:string;value:string;change:string;icon:React.ReactNode;positive?:boolean;note:string}){
 return <div className="stat-card"><div className="stat-top"><span>{title}</span><div className="stat-icon">{icon}</div></div><div className="stat-value">{value}</div><div className="stat-bottom"><span className={`change ${positive?'up':'down'}`}>{positive?<TrendingUp size={13}/>:<ArrowDownLeft size={13}/>} {change}</span><small>{note}</small></div></div>
}
function Overview({summary,period,setPeriod,notify}:{summary:any;period:string;setPeriod:(s:string)=>void;notify:(s:string)=>void}){
 return <>
  <div className="stats-grid">
   <StatCard title="إجمالي الزوار" value={summary?.visitors??'24,892'} change="+18.6%" icon={<Users/>} note="مقارنة بالفترة السابقة"/>
   <StatCard title="مشاهدات الإشعارات" value={summary?.impressions??'86,420'} change="+12.4%" icon={<Eye/>} note="مقارنة بالفترة السابقة"/>
   <StatCard title="معدل النقر" value="8.42%" change="+2.1%" icon={<MousePointerClick/>} note="مقارنة بالفترة السابقة"/>
   <StatCard title="مبيعات منسوبة" value="31,850 ر.س" change="+15.8%" icon={<TrendingUp/>} note="قيمة تجريبية للعرض"/>
  </div>
  <div className="dashboard-grid">
   <section className="panel performance-panel"><div className="panel-head"><div><h3>أداء المنصة</h3><p>نظرة على تفاعل الزوار خلال الفترة المحددة</p></div><select value={period} onChange={e=>setPeriod(e.target.value)}><option>آخر 30 يوماً</option><option>آخر 7 أيام</option><option>آخر 90 يوماً</option></select></div>
    <div className="chart-legend"><span><i className="legend-green"/> الزيارات</span><span><i className="legend-gold"/> التفاعلات</span></div>
    <div className="chart"><div className="y-labels"><span>10k</span><span>7.5k</span><span>5k</span><span>2.5k</span><span>0</span></div><div className="chart-main"><div className="grid-lines"><i/><i/><i/><i/><i/></div><div className="bars">{chartValues.map((v,i)=><div className="bar-group" key={i}><div className="bar green" style={{height:`${v}%`}}/><div className="bar gold" style={{height:`${Math.max(12,v*.58)}%`}}/></div>)}</div><div className="x-labels"><span>1</span><span>5</span><span>10</span><span>15</span><span>20</span><span>25</span><span>30</span></div></div></div>
   </section>
   <section className="panel"><div className="panel-head"><div><h3>ملخص النشاط</h3><p>آخر التحديثات على المنصة</p></div><button className="text-button" onClick={()=>notify('لا توجد أنشطة إضافية')}>عرض الكل</button></div>
    <div className="activity-list"><ActivityRow icon={<Store/>} title="تمت إضافة متجر نوفا" time="منذ 12 دقيقة" color="green"/><ActivityRow icon={<BellRing/>} title="إشعار المشتريات نشط" time="منذ 38 دقيقة" color="gold"/><ActivityRow icon={<Megaphone/>} title="تم تحديث حملة نهاية الأسبوع" time="منذ ساعة" color="purple"/><ActivityRow icon={<Users/>} title="انضمام متجر جديد" time="منذ 3 ساعات" color="blue"/></div>
   </section>
  </div>
  <div className="bottom-grid">
   <section className="panel"><div className="panel-head"><div><h3>أفضل المتاجر أداءً</h3><p>حسب المبيعات المنسوبة — بيانات تجريبية</p></div><button className="text-button" onClick={()=>notify('انتقل إلى صفحة المتاجر من القائمة')}>عرض المتاجر</button></div><div className="table-wrap"><table><thead><tr><th>المتجر</th><th>الزيارات</th><th>المبيعات</th><th>الحالة</th></tr></thead><tbody><tr><td><StoreName name="متجر نوفا" sub="nova-store.sa" tone="mint"/></td><td>1,284</td><td className="strong">18,450 ر.س</td><td><Status text="متصل"/></td></tr><tr><td><StoreName name="عالم العطور" sub="perfume-world.com" tone="sand"/></td><td>862</td><td className="strong">12,720 ر.س</td><td><Status text="متصل"/></td></tr></tbody></table></div></section>
   <section className="panel quick-panel"><div className="panel-head"><div><h3>إجراءات سريعة</h3><p>ابدأ بإعداد أدواتك التسويقية</p></div></div><button onClick={()=>notify('سيتم تفعيل معالج ربط المتجر لاحقاً')}><span className="quick-icon"><Store/></span><span><b>ربط متجر جديد</b><small>اربط متجرك الإلكتروني</small></span><ArrowUpLeft/></button><button onClick={()=>notify('محرر الإشعارات قيد التجهيز')}><span className="quick-icon gold-bg"><BellRing/></span><span><b>إنشاء إشعار</b><small>صمم إشعاراً لزوارك</small></span><ArrowUpLeft/></button><button onClick={()=>notify('منشئ الحملات قيد التجهيز')}><span className="quick-icon purple-bg"><Megaphone/></span><span><b>إنشاء حملة</b><small>ابدأ حملة تسويقية</small></span><ArrowUpLeft/></button></section>
  </div>
 </>
}
function ActivityRow({icon,title,time,color}:{icon:React.ReactNode;title:string;time:string;color:string}){return <div className="activity-row"><div className={`activity-icon ${color}`}>{icon}</div><div><b>{title}</b><small>{time}</small></div><span className="activity-check"><CheckCircle2 size={15}/></span></div>}
function StoreName({name,sub,tone}:{name:string;sub:string;tone:string}){return <div className="store-name"><div className={`store-avatar ${tone}`}><ShoppingBag size={17}/></div><div><b>{name}</b><small>{sub}</small></div></div>}
function Status({text}:{text:string}){return <span className={`status ${text==='متصل'?'connected':'pending'}`}><i/>{text}</span>}
function Stores({stores,onAdd,search,setSearch,notify}:{stores:any[];onAdd:()=>void;search:string;setSearch:(s:string)=>void;notify:(s:string)=>void}){
 return <><SectionHead title="متاجرك" sub="أدر اتصالات المتاجر وتابع نشاطها." action={<button className="button button-primary" onClick={onAdd}><Plus size={16}/> إضافة متجر</button>}/><div className="panel stores-panel"><div className="toolbar"><div className="search-box"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="ابحث باسم المتجر أو النطاق..."/></div><button className="button button-light" onClick={()=>notify('خيارات التصفية ستتاح لاحقاً')}><Filter size={16}/> تصفية</button></div><div className="table-wrap"><table><thead><tr><th>المتجر</th><th>المنصة</th><th>الزوار</th><th>المبيعات المنسوبة</th><th>الحالة</th><th></th></tr></thead><tbody>{stores.map((s,i)=><tr key={s.domain}><td><StoreName name={s.name} sub={s.domain} tone={s.tone}/></td><td>{s.platform}</td><td>{s.visitors}</td><td className="strong">{s.sales}</td><td><Status text={s.status}/></td><td><button className="more-btn" onClick={()=>notify('إدارة المتجر ستتاح بعد تطوير الربط')}><MoreHorizontal/></button></td></tr>)}</tbody></table>{stores.length===0&&<div className="empty">لا توجد نتائج مطابقة لبحثك.</div>}</div><div className="table-foot">عرض {stores.length} متاجر تجريبية</div></div></>
}
function Notifications({notify}:{notify:(s:string)=>void}){
 return <><SectionHead title="الإشعارات الذكية" sub="أنشئ تجارب تفاعلية تساعد زوار المتجر على اتخاذ قرار الشراء." action={<button className="button button-primary" onClick={()=>notify('محرر الإشعارات قيد التطوير')}><Plus size={16}/> إنشاء إشعار</button>}/><div className="stats-grid compact"><StatCard title="إجمالي المشاهدات" value="26,470" change="+14.2%" icon={<Eye/>} note="هذا الشهر"/><StatCard title="إجمالي النقرات" value="2,324" change="+8.6%" icon={<MousePointerClick/>} note="هذا الشهر"/><StatCard title="متوسط التفاعل" value="8.78%" change="+1.4%" icon={<Activity/>} note="هذا الشهر"/></div><div className="panel"><div className="panel-head"><div><h3>قائمة الإشعارات</h3><p>أداء الإشعارات التجريبية</p></div><button className="button button-light" onClick={()=>notify('تم تحديث القائمة التجريبية')}><Activity size={15}/> تحديث</button></div><div className="table-wrap"><table><thead><tr><th>اسم الإشعار</th><th>النوع</th><th>المشاهدات</th><th>النقرات</th><th>معدل النقر</th><th>الحالة</th></tr></thead><tbody>{notifications.map(n=><tr key={n.title}><td className="strong">{n.title}</td><td>{n.type}</td><td>{n.views}</td><td>{n.clicks}</td><td>{n.rate}</td><td><Status text={n.status==='نشط'?'متصل':'متوقف'}/></td></tr>)}</tbody></table></div></div></>
}
function Campaigns({notify}:{notify:(s:string)=>void}){
 return <><SectionHead title="الحملات التسويقية" sub="خطط لحملاتك وتابع نتائجها من مكان واحد." action={<button className="button button-primary" onClick={()=>notify('منشئ الحملات قيد التطوير')}><Plus size={16}/> حملة جديدة</button>}/><div className="campaign-banner"><div className="banner-orb"><Sparkles size={26}/></div><div><b>اجعل رسالتك تصل في الوقت المناسب</b><p>ستتمكن من إنشاء شرائح جمهور وقواعد تشغيل تلقائية بعد تفعيل محرك الحملات.</p></div><span className="coming">قريباً</span></div><div className="panel"><div className="panel-head"><div><h3>حملاتك</h3><p>قائمة الحملات وحالتها</p></div><button className="button button-light" onClick={()=>notify('خيارات التصفية قيد التطوير')}><Filter size={15}/> تصفية</button></div><div className="table-wrap"><table><thead><tr><th>اسم الحملة</th><th>القناة</th><th>الجمهور</th><th>الحالة</th><th>معدل التفاعل</th></tr></thead><tbody>{campaigns.map(c=><tr key={c.name}><td className="strong">{c.name}</td><td>{c.channel}</td><td>{c.audience}</td><td><span className={`campaign-status ${c.status==='نشطة'?'active':c.status==='مسودة'?'draft':'scheduled'}`}>{c.status}</span></td><td>{c.result}</td></tr>)}</tbody></table></div></div></>
}
function Analytics({period,setPeriod}:{period:string;setPeriod:(s:string)=>void}){
 return <><SectionHead title="التحليلات والتقارير" sub="افهم أداء أدواتك التسويقية واتخذ قرارات مبنية على البيانات." action={<select className="select-control" value={period} onChange={e=>setPeriod(e.target.value)}><option>آخر 30 يوماً</option><option>آخر 7 أيام</option><option>آخر 90 يوماً</option></select>}/><div className="stats-grid"><StatCard title="الزوار" value="24,892" change="+18.6%" icon={<Users/>} note="مقارنة بالفترة السابقة"/><StatCard title="المشاهدات" value="86,420" change="+12.4%" icon={<Eye/>} note="مقارنة بالفترة السابقة"/><StatCard title="معدل النقر" value="8.42%" change="+2.1%" icon={<MousePointerClick/>} note="مقارنة بالفترة السابقة"/><StatCard title="قيمة المبيعات" value="31,850 ر.س" change="+15.8%" icon={<TrendingUp/>} note="بيانات تجريبية"/></div><div className="panel analytics-note"><div className="note-icon"><BarChart3/></div><div><h3>تحليلات تجريبية</h3><p>الأرقام المعروضة في هذه النسخة توضيحية فقط. بعد ربط المتاجر وتفعيل التتبع سنستبدلها ببيانات فعلية مع توضيح مصدر الإسناد وطريقة احتساب التحويلات.</p></div></div></>
}
function SettingsPage({notify}:{notify:(s:string)=>void}){
 return <><SectionHead title="إعدادات المنصة" sub="إدارة تفضيلات مساحة العمل وبيانات الحساب."/><div className="settings-grid"><div className="panel settings-card"><div className="settings-symbol"><Settings/></div><h3>بيانات مساحة العمل</h3><p>اسم مساحة العمل والمنطقة الزمنية واللغة.</p><label>اسم مساحة العمل</label><input defaultValue="مساحة العمل التجريبية"/><label>اللغة</label><select defaultValue="ar"><option value="ar">العربية</option><option value="en">English</option></select><label>المنطقة الزمنية</label><select defaultValue="Asia/Riyadh"><option value="Asia/Riyadh">الرياض (UTC+3)</option></select><button className="button button-primary" onClick={()=>notify('تم حفظ الإعدادات محلياً للعرض فقط')}>حفظ التغييرات</button></div><div className="panel settings-card"><div className="settings-symbol gold-bg"><Bell/></div><h3>التنبيهات</h3><p>تفضيلات تنبيهات مساحة العمل.</p><ToggleRow title="تنبيهات نشاط المتاجر" desc="عند ربط متجر أو انقطاع الاتصال" defaultOn/><ToggleRow title="ملخص الأداء الأسبوعي" desc="ملخص أسبوعي لأهم المؤشرات" defaultOn/><ToggleRow title="تنبيهات الحملات" desc="عند بدء الحملة أو انتهائها" defaultOn={false}/></div></div></>
}
function ToggleRow({title,desc,defaultOn}:{title:string;desc:string;defaultOn:boolean}){
 const [on,setOn]=useState(defaultOn)
 return <div className="toggle-row"><div><b>{title}</b><small>{desc}</small></div><button className={`toggle ${on?'on':''}`} onClick={()=>setOn(!on)} aria-label={title}><i/></button></div>
}
