import { Plus, FileText, Package, ArrowLeft } from 'lucide-react'
import './HomePage.css'
export default function HomePage({ onNavigate }) {
  return (
    <div className="home-page">
      <section className="welcome-section">
        <div>
          <h1>مرحباً بك في SmartQuotations</h1>
          <p>أنشئ عروض أسعار احترافية بمساعدة الذكاء الاصطناعي.</p>
        </div>

        <button onClick={() => onNavigate?.('new-quotation')}>
          <Plus size={19} />
          عرض سعر جديد
        </button>
      </section>

      <section className="quick-actions">
        <button onClick={() => onNavigate?.('quotations')}>
          <FileText size={23} />
          <span>عروض الأسعار</span>
          <ArrowLeft size={17} />
        </button>

        <button onClick={() => onNavigate?.('products')}>
          <Package size={23} />
          <span>إدارة المنتجات</span>
          <ArrowLeft size={17} />
        </button>
      </section>

      <section className="recent-section">
        <div className="section-heading">
          <h2>أحدث عروض الأسعار</h2>
          <button onClick={() => onNavigate?.('quotations')}>
            عرض الكل
          </button>
        </div>

        <div className="empty-state">
          <FileText size={38} />
          <h3>لا توجد عروض أسعار بعد</h3>
          <p>ابدأ بإنشاء أول عرض سعر لك.</p>
          <button onClick={() => onNavigate?.('new-quotation')}>
            إنشاء أول عرض
          </button>
        </div>
      </section>
    </div>
  )
}