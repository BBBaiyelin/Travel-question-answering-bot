const SAGE = "#4A6B5A";
const GOLD = "#C7A36A";

/**
 * 太原地标线描天际线背景：纯 SVG，无 WebGL。
 * 由远及近为：暖白天空 + 暑黄光晕 → 层叠远山 → 底部太原地标线描
 * （晋祠圣母殿 / 山西博物院 / 永祚寺双塔 / 蒙山大佛）。
 * 全部为低透明度细线描，作为页面静态背景，不抢内容。
 */
export function SkylineBackground() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden">
      {/* 顶部柔光与暖色基调 */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_72%_-10%,rgba(199,163,106,0.16),transparent_46%),radial-gradient(circle_at_18%_0%,rgba(74,107,90,0.08),transparent_40%)]" />

      <svg
        className="absolute inset-0 h-full w-full"
        viewBox="0 0 1440 900"
        preserveAspectRatio="xMidYMax slice"
        aria-hidden="true"
        fill="none"
      >
        {/* 暑黄日晕 */}
        <circle cx="1190" cy="190" r="96" fill={GOLD} opacity="0.14" />
        <circle cx="1190" cy="190" r="96" stroke={GOLD} strokeOpacity="0.22" strokeWidth="1.5" />

        {/* 远山三层 */}
        <path
          d="M0 560 L180 470 L300 540 L470 438 L640 520 L820 430 L1020 520 L1210 452 L1440 536 L1440 900 L0 900 Z"
          fill={SAGE}
          opacity="0.1"
        />
        <path
          d="M0 648 L220 560 L420 642 L640 558 L860 648 L1080 574 L1300 650 L1440 606 L1440 900 L0 900 Z"
          fill={SAGE}
          opacity="0.15"
        />

        {/* 地平线 + 近景地面 */}
        <line x1="0" y1="772" x2="1440" y2="772" stroke={SAGE} strokeOpacity="0.4" strokeWidth="1.6" />
        <rect x="0" y="772" width="1440" height="128" fill={SAGE} opacity="0.07" />

        {/* === 晋祠圣母殿（左）=== */}
        <g
          transform="translate(150 0)"
          stroke={SAGE}
          strokeOpacity="0.55"
          strokeWidth="2"
          strokeLinejoin="round"
          strokeLinecap="round"
          fill={SAGE}
          fillOpacity="0.08"
        >
          {/* 台基 */}
          <path d="M-14 772 L-14 752 L214 752 L214 772" />
          {/* 立柱 */}
          <path d="M6 752 L6 700 M52 752 L52 700 M100 752 L100 700 M148 752 L148 700 M194 752 L194 700" strokeOpacity="0.3" fill="none" />
          {/* 下层重檐（屋角起翘） */}
          <path d="M-18 702 C30 678 170 678 218 702 L196 700 C150 686 50 686 4 700 Z" />
          {/* 下层屋脊到檐口 */}
          <path d="M22 668 C70 650 130 650 178 668 L218 702 M22 668 L-18 702" fill="none" />
          {/* 上层重檐 */}
          <path d="M40 644 C72 628 128 628 160 644 L150 642 C120 632 80 632 50 642 Z" />
          {/* 正脊与鸱吻 */}
          <path d="M58 618 C84 606 116 606 142 618 L160 644 M58 618 L40 644" fill="none" />
          <path d="M56 618 q-8 -10 2 -16 M144 618 q8 -10 -2 -16" strokeOpacity="0.32" fill="none" />
        </g>

        {/* === 山西博物院（中，斗形）=== */}
        <g
          transform="translate(560 0)"
          stroke={SAGE}
          strokeOpacity="0.55"
          strokeWidth="2"
          strokeLinejoin="round"
          fill={GOLD}
          fillOpacity="0.07"
        >
          {/* 主体倒梯形（上大下小） */}
          <path d="M22 772 L52 656 L188 656 L218 772 Z" />
          {/* 顶部出檐 */}
          <path d="M40 656 L8 632 L232 632 L200 656" />
          {/* 横向分层 */}
          <path d="M36 712 L204 712 M30 684 L210 684" strokeOpacity="0.24" fill="none" />
        </g>

        {/* === 永祚寺双塔（右中）=== */}
        <g transform="translate(910 0)" stroke={SAGE} strokeOpacity="0.6" strokeWidth="2" strokeLinejoin="round" fill="none">
          {[0, 78].map((dx) => (
            <g key={dx} transform={`translate(${dx} 0)`}>
              {/* 塔身锥形轮廓 */}
              <path d="M6 772 L12 470 L40 470 L46 772" fill={SAGE} fillOpacity="0.05" />
              {/* 塔刹 */}
              <path d="M26 470 L26 446 M19 458 L33 458" strokeOpacity="0.4" />
              <circle cx="26" cy="442" r="4" fill={GOLD} fillOpacity="0.5" stroke="none" />
              {/* 各层檐 */}
              {[506, 542, 578, 614, 650, 686, 722].map((y, i) => (
                <path key={y} d={`M${9 + i * 0.4} ${y} L${43 - i * 0.4} ${y}`} strokeOpacity="0.3" />
              ))}
            </g>
          ))}
        </g>

        {/* === 蒙山大佛（右）=== */}
        <g
          transform="translate(1170 0)"
          stroke={SAGE}
          strokeOpacity="0.55"
          strokeWidth="2"
          strokeLinejoin="round"
          fill={SAGE}
          fillOpacity="0.08"
        >
          {/* 崖体 */}
          <path d="M-26 772 L-26 560 L150 560 L150 772" fillOpacity="0.04" />
          {/* 佛身（结跏趺坐轮廓） */}
          <path d="M30 772 C8 740 8 690 22 660 C28 632 44 614 62 614 C80 614 96 632 102 660 C116 690 116 740 94 772 Z" />
          {/* 佛首 */}
          <circle cx="62" cy="596" r="26" />
          {/* 肉髻 */}
          <path d="M50 576 C54 564 70 564 74 576" fill="none" strokeOpacity="0.34" />
          {/* 双手合于腹前 */}
          <path d="M40 716 C52 704 72 704 84 716" fill="none" strokeOpacity="0.3" />
        </g>
      </svg>

      {/* 底部极轻柔化，避免线描过硬 */}
      <div className="absolute inset-x-0 bottom-0 h-1/4 bg-[linear-gradient(180deg,transparent,rgba(244,239,227,0.25))]" />
    </div>
  );
}
