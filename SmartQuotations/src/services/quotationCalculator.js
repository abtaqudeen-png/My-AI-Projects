
function roundMoney(value) {
  return Math.round((value + Number.EPSILON) * 100) / 100
}

export function calculateQuotation({
  items = [],
  discountAmount = 0,
  taxRate = 15,
}) {
  const errors = []

  const rate = Number(taxRate)
  const discount = Number(discountAmount)

  if (!Number.isFinite(rate) || rate < 0 || rate > 100) {
    errors.push('نسبة الضريبة يجب أن تكون بين 0 و100.')
  }

  if (!Number.isFinite(discount) || discount < 0) {
    errors.push('قيمة الخصم غير صحيحة.')
  }

  const calculatedItems = items.map((item, index) => {
    const quantity = Number(item.quantity)
    const unitPrice = Number(item.unit_price)

    if (item.pricing_status === 'unpriced') {
      return { ...item, total: null }
    }

    if (!Number.isFinite(quantity) || quantity <= 0) {
      errors.push(`كمية البند ${index + 1} غير صحيحة.`)
    }

    if (!Number.isFinite(unitPrice) || unitPrice < 0) {
      errors.push(`سعر البند ${index + 1} غير صحيح.`)
    }

    return {
      ...item,
      total: roundMoney(quantity * unitPrice),
    }
  })

  const unpricedCount = calculatedItems.filter(
    item => item.pricing_status === 'unpriced'
  ).length

  const invalidItems = calculatedItems.filter(
    item => item.total === undefined
  ).length

  const subtotal = roundMoney(
    calculatedItems.reduce(
      (sum, item) => sum + (item.total || 0),
      0
    )
  )

  if (discount > subtotal) {
    errors.push('الخصم لا يمكن أن يتجاوز المجموع الفرعي.')
  }

  const taxableAmount = Math.max(0, subtotal - discount)

  const taxAmount = roundMoney(
    taxableAmount * (rate / 100)
  )

  const total = roundMoney(taxableAmount + taxAmount)

  return {
    items: calculatedItems,
    subtotal,
    discountAmount: roundMoney(discount),
    taxRate: rate,
    taxAmount,
    total,
    unpricedCount,
    canApprove:
      errors.length === 0 &&
      unpricedCount === 0 &&
      invalidItems === 0,
    errors,
  }
}
