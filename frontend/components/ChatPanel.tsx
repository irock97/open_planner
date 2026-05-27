"use client";

import { FormEvent, useState } from "react";
import { sendChatMessage } from "@/lib/api";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export function ChatPanel() {
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isSending, setIsSending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (text.length === 0 || isSending) {
      return;
    }

    setInput("");
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", content: text }]);

    try {
      const response = await sendChatMessage(text, conversationId);
      setConversationId(response.conversation_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", content: response.response }
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: "assistant", content: "请求失败，请确认后端服务正在运行。" }
      ]);
    } finally {
      setIsSending(false);
    }
  }

  return (
    <section className="rounded-lg border border-line bg-white">
      <div className="border-b border-line px-4 py-3">
        <h2 className="font-semibold text-ink">聊天入口</h2>
      </div>
      <div className="grid min-h-80 content-start gap-3 p-4">
        {messages.length === 0 ? (
          <p className="text-sm text-muted">输入一句话创建任务或目标。</p>
        ) : null}
        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={
              message.role === "user"
                ? "ml-auto max-w-[80%] rounded-lg bg-accent px-3 py-2 text-sm text-white"
                : "mr-auto max-w-[80%] whitespace-pre-wrap rounded-lg bg-surface px-3 py-2 text-sm text-ink"
            }
          >
            {message.content}
          </div>
        ))}
      </div>
      <form onSubmit={onSubmit} className="flex gap-2 border-t border-line p-4">
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          className="min-h-11 flex-1 rounded-md border border-line px-3 outline-none focus:border-accent"
          aria-label="聊天输入"
        />
        <button
          type="submit"
          className="min-h-11 rounded-md bg-accent px-4 text-white disabled:opacity-60"
          disabled={isSending}
        >
          发送
        </button>
      </form>
    </section>
  );
}
