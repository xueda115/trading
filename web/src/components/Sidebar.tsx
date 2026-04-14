import Link from 'next/link';

const nav = [
  { href: '/', label: '首页' },
  { href: '/watchlist', label: '关注' },
  { href: '/history', label: '历史' },
];

export default function Sidebar() {
  return (
    <aside className="w-[240px] border-r border-line bg-bg1">
      <div className="px-4 py-5">
        <div className="text-sm font-semibold tracking-tight">TradingAgents</div>
        <div className="mt-1 text-xs text-text3">Finance Terminal · V1</div>
      </div>
      <nav className="px-2 pb-4">
        {nav.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="block rounded-md px-3 py-2 text-sm text-text2 hover:bg-bg2 hover:text-text1"
          >
            {item.label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}
