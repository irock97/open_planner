import { AppShell } from "@/components/AppShell";
import { TaskList } from "@/components/TaskList";
import { fetchTodayTasks } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function TasksPage() {
  const tasks = await fetchTodayTasks();
  return (
    <AppShell>
      <div className="grid gap-4">
        <h2 className="text-2xl font-semibold text-ink">任务</h2>
        <TaskList tasks={tasks} />
      </div>
    </AppShell>
  );
}
