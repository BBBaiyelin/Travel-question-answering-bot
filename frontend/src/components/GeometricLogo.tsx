export function GeometricLogo({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 120 120"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* 印章式圆角外框 */}
      <rect x="8" y="8" width="104" height="104" rx="26" fill="#4A6B5A" fillOpacity="0.06" stroke="#4A6B5A" strokeOpacity="0.5" strokeWidth="2.4" />
      {/* 暑黄日 */}
      <circle cx="84" cy="40" r="12" fill="#C7A36A" fillOpacity="0.85" />
      {/* 远山 */}
      <path d="M20 86 L44 64 L60 78 L82 56 L100 86 Z" fill="#4A6B5A" fillOpacity="0.16" />
      {/* 永祚寺双塔 */}
      <g stroke="#4A6B5A" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" fill="#4A6B5A" fillOpacity="0.12">
        <path d="M40 92 L43 50 L51 50 L54 92 Z" />
        <path d="M66 92 L69 50 L77 50 L85 92 Z M66 92 L69 50" />
        <path d="M47 50 L47 42 M73 50 L73 42" strokeWidth="2.4" />
      </g>
      {/* 地平线 */}
      <line x1="24" y1="92" x2="96" y2="92" stroke="#4A6B5A" strokeOpacity="0.45" strokeWidth="2.6" strokeLinecap="round" />
    </svg>
  );
}
