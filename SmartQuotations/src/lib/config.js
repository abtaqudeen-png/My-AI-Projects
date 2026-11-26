
export const APP_NAME = 'SmartQuotations'

export const DEFAULT_CURRENCY = 'SAR'

export const DEFAULT_TAX_RATE = 15

export const SUPPORTED_CURRENCIES = [
  {
    code: 'SAR',
    name: 'الريال السعودي',
    symbol: 'ر.س',
  },
  {
    code: 'YER',
    name: 'الريال اليمني',
    symbol: 'ر.ي',
  },
  {
    code: 'USD',
    name: 'الدولار الأمريكي',
    symbol: '$',
  },
]

export function getCurrencySymbol(code) {
  return SUPPORTED_CURRENCIES.find(
    currency => currency.code === code
  )?.symbol || 'ر.س'
}
