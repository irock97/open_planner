import Link from "next/link";

const navItems = [
  { href: "/", label: "今日" },
  { href: "/tasks", label: "任务" },
  { href: "/memory", label: "记忆" },
  { href: "/activity", label: "活动" }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto grid min-h-screen max-w-7xl grid-cols-[220px_1fr] gap-6 px-6 py-6">
      <aside className="rounded-lg border border-line bg-white p-4">
        <h1 className="mb-6 text-xl font-semibold text-ink">日常助手</h1>
        <nav className="grid gap-2">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-md px-3 py-2 text-sm text-muted hover:bg-surface hover:text-ink"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <section>{children}</section>
    </main>
  );
}
