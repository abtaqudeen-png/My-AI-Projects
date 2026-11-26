
export function matchProduct(item, products) {
  const normalize = value =>
    String(value || '')
      .trim()
      .toLowerCase()
      .replace(/[أإآ]/g, 'ا')
      .replace(/ة/g, 'ه')
      .replace(/\s+/g, ' ')

  const itemName = normalize(item.name)

  if (!itemName) {
    return {
      matched: false,
      reason: 'اسم البند غير متوفر',
      product: null,
    }
  }

  const exactMatch = products.find(
    product => normalize(product.name) === itemName
  )

  if (exactMatch) {
    return {
      matched: true,
      reason: 'تطابق الاسم',
      product: exactMatch,
    }
  }

  const partialMatches = products.filter(product => {
    const productName = normalize(product.name)

    return (
      productName.includes(itemName) ||
      itemName.includes(productName)
    )
  })

  if (partialMatches.length === 1) {
    return {
      matched: false,
      reason: 'تطابق جزئي يحتاج مراجعة',
      product: partialMatches[0],
    }
  }

  return {
    matched: false,
    reason: partialMatches.length > 1
      ? 'يوجد أكثر من منتج محتمل'
      : 'لا يوجد منتج مطابق',
    product: null,
  }
}

export function matchProducts(items, products) {
  return items.map(item => ({
    ...item,
    match: matchProduct(item, products),
  }))
}
