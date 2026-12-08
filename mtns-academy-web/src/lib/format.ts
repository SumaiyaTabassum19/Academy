/** Presentation helpers. Locale is fixed to en-BD so server and client render
 *  the same string — a locale read from the request would hydrate mismatched. */

const DATE = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '';
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '' : DATE.format(date);
}

/** Money arrives as a decimal string and stays a string all the way here.
 *  Parsing it to a Number would reintroduce exactly the float rounding the
 *  backend refuses at construction. */
export function formatPrice(amount: string, currency: string): string {
  const [whole, fraction = '00'] = amount.split('.');
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const symbol = currency === 'BDT' ? '৳' : `${currency} `;
  return fraction === '00' ? `${symbol}${grouped}` : `${symbol}${grouped}.${fraction}`;
}

export function formatDuration(minutes: number | null | undefined): string {
  if (!minutes) return '';
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${rest} min`;
  return rest ? `${hours} hr ${rest} min` : `${hours} hr`;
}

/** Strips tags so an excerpt can be built from HTML without rendering it. */
export function plainText(html: string, maxLength = 200): string {
  const text = html.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  return text.length <= maxLength ? text : `${text.slice(0, maxLength - 1).trimEnd()}…`;
}
