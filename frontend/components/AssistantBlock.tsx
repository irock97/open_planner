import type { AssistantMessageBlock } from "@/lib/types";

type SearchResult = {
  title?: string;
  url?: string;
  snippet?: string;
};

export function AssistantBlock({ block }: { block: AssistantMessageBlock }) {
  if (block.type === "text") {
    return <p className="whitespace-pre-wrap">{textValue(block.content.text)}</p>;
  }

  if (block.type === "search_results") {
    const results = Array.isArray(block.content.results) ? (block.content.results as SearchResult[]) : [];
    return (
      <div className="grid gap-2">
        {results.map((result, index) => (
          <a
            key={`${result.url ?? "result"}-${index}`}
            href={result.url}
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-line bg-white px-3 py-2 hover:border-accent"
          >
            <span className="block font-medium text-ink">{result.title ?? "搜索结果"}</span>
            {result.snippet ? (
              <span className="mt-1 block text-muted">{result.snippet}</span>
            ) : null}
          </a>
        ))}
      </div>
    );
  }

  if (block.type === "human_request") {
    return <p className="whitespace-pre-wrap">{textValue(block.content.prompt)}</p>;
  }

  if (block.type === "action_summary") {
    return (
      <p className="whitespace-pre-wrap">
        {textValue(block.content.summary ?? block.content.message)}
      </p>
    );
  }

  if (block.type === "unsupported") {
    return <p className="whitespace-pre-wrap text-muted">{textValue(block.content.reason)}</p>;
  }

  if (block.type === "error") {
    return <p className="whitespace-pre-wrap text-red-700">{textValue(block.content.message)}</p>;
  }

  return (
    <pre className="overflow-auto rounded-md bg-white p-3 text-xs">
      {JSON.stringify(block.content, null, 2)}
    </pre>
  );
}

function textValue(value: unknown): string {
  return typeof value === "string" && value.length > 0 ? value : "已处理。";
}
