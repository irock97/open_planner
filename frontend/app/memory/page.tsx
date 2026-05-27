import { AppShell } from "@/components/AppShell";

export default function MemoryPage() {
  return (
    <AppShell>
      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="text-2xl font-semibold text-ink">记忆</h2>
        <p className="mt-2 text-sm text-muted">V0 显示结构化记忆入口，编辑能力在后续任务中加入。</p>
      </section>
    </AppShell>
  );
}
