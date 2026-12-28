export function ProofA11yLogo({ size = 34 }: { size?: number }) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
        className="shrink-0 drop-shadow-sm"
      >
        <defs>
          <linearGradient id="pa-logo-bg" x1="6" y1="4" x2="58" y2="60" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#2f6e2f" />
            <stop offset="55%" stopColor="#1c4722" />
            <stop offset="100%" stopColor="#0d2614" />
          </linearGradient>
          <linearGradient id="pa-logo-ring" x1="14" y1="14" x2="50" y2="50" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#f3c98e" />
            <stop offset="50%" stopColor="#6ee7b7" />
            <stop offset="100%" stopColor="#f48fb1" />
          </linearGradient>
        </defs>
        <rect x="2" y="2" width="60" height="60" rx="18" fill="url(#pa-logo-bg)" />
        <rect
          x="2.75"
          y="2.75"
          width="58.5"
          height="58.5"
          rx="17.25"
          stroke="white"
          strokeOpacity="0.3"
          strokeWidth="1.5"
        />
        <path
          d="M32 13L47 19.2V31.4C47 41.2 40.6 48.6 32 52C23.4 48.6 17 41.2 17 31.4V19.2L32 13Z"
          stroke="url(#pa-logo-ring)"
          strokeWidth="2.6"
          strokeLinejoin="round"
          fill="white"
          fillOpacity="0.06"
        />
        <path
          d="M24.8 32.3L29.7 37.2L39.6 26.8"
          stroke="#f8fff9"
          strokeWidth="3.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="32" cy="21.5" r="2.2" fill="#f3c98e" />
      </svg>
      <span className="text-[1.06rem] font-semibold tracking-tight text-[var(--color-ink)]">
        Proof
        <span className="font-italic-accent text-[1.18rem] font-normal text-[var(--color-brand)]">
          A11y
        </span>
      </span>
    </span>
  );
}
