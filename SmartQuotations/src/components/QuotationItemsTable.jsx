
import { matchProduct } from '../services/productMatcher'
import { Plus, Trash2 } from 'lucide-react'
import './QuotationItemsTable.css'
export default function QuotationItemsTable({
  items,
  products,
  onChange,
}) {
  function updateItem(index, changes) {
    onChange(items.map((item, i) =>
      i === index ? { ...item, ...changes } : item
    ))
  }

  function addItem() {
    onChange([
      ...items,
      {
        product_id: null,
        item_name: '',
        unit: 'قطعة',
        quantity: 1,
        unit_price: 0,
        pricing_status: 'unpriced',
      },
    ])
  }

  function removeItem(index) {
    onChange(items.filter((_, i) => i !== index))
  }

  function selectProduct(index, productId) {
    const product = products.find(p => p.id === productId)

    if (!product) return

    updateItem(index, {
      product_id: product.id,
      item_name: product.name,
      unit: product.unit,
      unit_price: Number(product.selling_price),
      pricing_status: 'priced',
    })
  }

  return (
    <div className="quotation-items">
      <div className="items-heading">
        <h2>بنود عرض السعر</h2>
        <button type="button" onClick={addItem}>
          <Plus size={17} />
          إضافة بند
        </button>
      </div>

      {items.length === 0 ? (
        <p className="items-empty">
          ستظهر البنود المستخرجة من طلب العميل هنا.
        </p>
      ) : (
        <div className="items-table-wrapper">
          <table className="items-table">
            <thead>
              <tr>
                <th>البند</th>
                <th>حالة المطابقة</th>
                <th>الكمية</th>
                <th>سعر الوحدة</th>
                <th>الإجمالي</th>
                <th></th>
              </tr>
            </thead>

            <tbody>
              {items.map((item, index) => {
                const match = matchProduct(
  { name: item.item_name },
  products
)
                const total =
                  Number(item.quantity) * Number(item.unit_price)

                return (
                  <tr key={index}>
                    <td>
                      <input
                        value={item.item_name}
                        placeholder="اسم البند"
                        onChange={e => updateItem(index, {
                          item_name: e.target.value,
                          product_id: null,
                          pricing_status: 'unpriced',
                        })}
                      />

                      <select
                        value={item.product_id || ''}
                        onChange={e =>
                          selectProduct(index, e.target.value)
                        }
                      >
                        <option value="">اختيار منتج</option>
                        {products.map(product => (
                          <option key={product.id} value={product.id}>
                            {product.name}
                          </option>
                        ))}
                      </select>
                    </td>

                    <td>
                      {item.product_id ? (
                        <span className="match-success">مطابق</span>
                      ) : match.product ? (
                        <span className="match-warning">يحتاج مراجعة</span>
                      ) : (
                        <span className="match-error">غير مطابق</span>
                      )}
                    </td>

                    <td>
                      <input
                        type="number"
                        min="0.01"
                        step="0.01"
                        value={item.quantity}
                        onChange={e => updateItem(index, {
                          quantity: e.target.value,
                        })}
                      />
                    </td>

                    <td>
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        value={item.unit_price}
                        onChange={e => updateItem(index, {
                          unit_price: e.target.value,
                          pricing_status: 'priced',
                        })}
                      />
                    </td>

                    <td>
                      {Number.isFinite(total)
                        ? total.toFixed(2)
                        : '—'}
                    </td>

                    <td>
                      <button
                        type="button"
                        onClick={() => removeItem(index)}
                        aria-label="حذف البند"
                      >
                        <Trash2 size={17} />
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
