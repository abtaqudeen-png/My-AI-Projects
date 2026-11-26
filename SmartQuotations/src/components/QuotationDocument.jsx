
import { getCurrencySymbol } from '../lib/config'
import './QuotationDocument.css'

export default function QuotationDocument({
  documentRef,
  logoUrl,
  companyName = 'اسم النشاط',
  companyAddress = '',
  companyPhone = '',
  companyTaxNumber = '',
  quotation,
  items = [],
}) {
  const currency = getCurrencySymbol(quotation?.currency || 'SAR')

  const formatMoney = value =>
    `${Number(value || 0).toLocaleString('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })} ${currency}`

  return (
    <article
      ref={documentRef}
      className="quotation-document"
      dir="rtl"
    >
      <header className="document-header">
        <div className="document-header-right">
          <h1>{companyName}</h1>
          {companyAddress && <p>{companyAddress}</p>}
          {companyPhone && <p>{companyPhone}</p>}
          {companyTaxNumber && (
            <p>الرقم الضريبي: {companyTaxNumber}</p>
          )}
        </div>

        <div className="document-header-center">
          {logoUrl && (
            <img
              src={logoUrl}
              alt="شعار النشاط"
              className="document-logo"
            />
          )}
          <h2>عرض سعر</h2>
        </div>

        <div className="document-header-left">
          <p>
            رقم العرض:
            <strong>{quotation?.quotation_number || '—'}</strong>
          </p>
          <p>
            التاريخ:
            <strong>
              {quotation?.created_at
                ? new Date(quotation.created_at).toLocaleDateString('ar-SA')
                : '—'}
            </strong>
          </p>
        </div>
      </header>

      <section className="document-introduction">
        <h3>اسم العميل: {quotation?.customer_name || '—'}</h3>
        <p>
          إلى من يهمه الأمر نقدم لكم عرض السعر هذا،
          آملين أن ينال رضاكم ويحقق تطلعاتكم.
        </p>
      </section>

      <section className="document-items">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>البيان</th>
              <th>الوحدة</th>
              <th>الكمية</th>
              <th>سعر الوحدة</th>
              <th>الإجمالي</th>
            </tr>
          </thead>

          <tbody>
            {items.map((item, index) => (
              <tr key={item.id || index}>
                <td>{index + 1}</td>
                <td className="document-item-name">{item.item_name}</td>
                <td>{item.unit || '—'}</td>
                <td>{item.quantity}</td>
                <td>{formatMoney(item.unit_price)}</td>
                <td className="document-item-total">
                  {formatMoney(item.total)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="document-totals">
        <div className="document-grand-total">
          <span>الإجمالي النهائي</span>
          <strong>{formatMoney(quotation?.total)}</strong>
        </div>
      </section>

      {quotation?.notes && (
        <section className="document-notes">
          <h3>ملاحظات وشروط</h3>
          <p>{quotation.notes}</p>
        </section>
      )}

      <footer className="document-footer">
        <p>شكراً لثقتكم بنا</p>
      </footer>
    </article>
  )
}
