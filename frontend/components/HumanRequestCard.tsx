import { useState } from "react";
import type { HumanRequest } from "@/lib/types";

type Props = {
  request: HumanRequest;
  disabled?: boolean;
  onAnswer: (response: Record<string, unknown>) => void;
};

export function HumanRequestCard({ request, disabled = false, onAnswer }: Props) {
  const [clarification, setClarification] = useState("");
  const isClarify = request.kind === "clarify";
  const options =
    request.options.length > 0
      ? request.options
      : [
          { label: "提交", value: "submit" },
          { label: "取消", value: "cancel" }
        ];

  return (
    <div className="rounded-lg border border-line bg-white p-3 text-sm shadow-sm">
      <p className="whitespace-pre-wrap text-ink">{request.prompt}</p>
      {isClarify ? (
        <textarea
          value={clarification}
          onChange={(event) => setClarification(event.target.value)}
          className="mt-3 min-h-24 w-full resize-none rounded-md border border-line px-3 py-2 outline-none focus:border-accent"
          placeholder="补充信息"
          disabled={disabled}
          onKeyDown={(event) => {
            if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
              onAnswer({ text: clarification });
            }
          }}
        />
      ) : null}
      <div className="mt-3 flex flex-wrap gap-2">
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            disabled={disabled}
            onClick={() =>
              onAnswer({
                value: option.value,
                ...(isClarify && option.value !== "cancel" ? { text: clarification } : {}),
                ...(option.value === "confirm" ? { confirmed: true } : {}),
                ...(option.payload ?? {})
              })
            }
            className={
              option.value === "cancel"
                ? "rounded-md border border-line px-3 py-2 text-ink disabled:opacity-60"
                : "rounded-md bg-accent px-3 py-2 text-white disabled:opacity-60"
            }
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );
}
