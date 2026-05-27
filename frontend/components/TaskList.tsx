import type { TaskItem } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

type Props = {
  tasks: TaskItem[];
};

export function TaskList({ tasks }: Props) {
  if (tasks.length === 0) {
    return (
      <div className="rounded-lg border border-line bg-white p-5 text-sm text-muted">
        今天还没有到期任务。
      </div>
    );
  }

  return (
    <div className="grid gap-3">
      {tasks.map((task) => (
        <article key={task.id} className="rounded-lg border border-line bg-white p-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="font-medium text-ink">{task.title}</h3>
              <p className="mt-1 text-sm text-muted">{task.due_at ?? "未设置截止时间"}</p>
            </div>
            <StatusBadge status={task.status} />
          </div>
        </article>
      ))}
    </div>
  );
}
