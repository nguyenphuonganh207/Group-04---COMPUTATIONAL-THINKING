export function ReceiptIcon({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
         strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3z" />
      <path d="M9.5 8h5M9.5 12h5" />
    </svg>
  );
}

export default function BrandMark() {
  return (
    <div className="brand">
      <span className="brand__icon"><ReceiptIcon /></span>
      <span className="brand__name">Smart<br />Receipt</span>
    </div>
  );
}
