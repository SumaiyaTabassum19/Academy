import { ImageResponse } from 'next/og';

import { SITE_NAME } from '@/lib/config';

export const alt = `${SITE_NAME} — courses, counselling, and admissions guidance`;
export const size = { width: 1200, height: 630 };
export const contentType = 'image/png';

/** Generated rather than a checked-in PNG, so the card cannot drift from the
 *  site's own wording. No custom font is fetched: a remote font here would make
 *  every OG render depend on a third-party host being up. */
export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          padding: '80px',
          background: '#CC444B',
          color: '#352526',
        }}
      >
        <div style={{ fontSize: 28, letterSpacing: 6, textTransform: 'uppercase', color: '#CC444B' }}>
          {SITE_NAME}
        </div>
        <div style={{ fontSize: 68, fontWeight: 700, marginTop: 24, lineHeight: 1.15 }}>
          Academic and professional courses, taught properly.
        </div>
        <div style={{ fontSize: 30, marginTop: 28, color: '#CC444B' }}>
          Courses · Counselling · Admissions guidance
        </div>
      </div>
    ),
    size,
  );
}
