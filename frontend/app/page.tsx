import { AppShell } from "@/components/AppShell";
import { ChatPanel } from "@/components/ChatPanel";
import { TaskList } from "@/components/TaskList";
import { fetchGoals, fetchTodayTasks } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const [tasks, goals] = await Promise.all([fetchTodayTasks(), fetchGoals()]);

  return (
    <AppShell>
      <div className="grid gap-6">
        <header>
          <h2 className="text-2xl font-semibold text-ink">今日</h2>
          <p className="mt-1 text-sm text-muted">查看今天要推进的任务，并随手输入新事项。</p>
        </header>
        <div className="grid grid-cols-[1fr_420px] gap-6">
          <section className="grid gap-4">
            <h3 className="font-semibold text-ink">今日任务</h3>
            <TaskList tasks={tasks} />
            <h3 className="font-semibold text-ink">活跃目标</h3>
            <div className="grid gap-3">
              {goals.length === 0 ? (
                <div className="rounded-lg border border-line bg-white p-5 text-sm text-muted">
                  还没有活跃目标。
                </div>
              ) : (
                goals.map((goal) => (
                  <article key={goal.id} className="rounded-lg border border-line bg-white p-4">
                    <h4 className="font-medium text-ink">{goal.title}</h4>
                    <p className="mt-1 text-sm text-muted">{goal.status}</p>
                  </article>
                ))
              )}
            </div>
          </section>
          <ChatPanel />
        </div>
      </div>
    </AppShell>
  );
}
