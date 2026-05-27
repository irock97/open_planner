type Props = {
  status: string;
};

export function StatusBadge({ status }: Props) {
  return (
    <span className="inline-flex min-h-7 items-center rounded-full border border-line bg-white px-3 text-sm text-muted">
      {status}
    </span>
  );
}
