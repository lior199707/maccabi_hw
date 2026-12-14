interface ClassifyErrorProps {
  message: string;
}

export function ClassifyError({ message }: ClassifyErrorProps) {
  return (
    <div role="alert" className="rounded-lg border border-red-300 bg-red-50 p-4 text-red-900">
      <p className="text-sm font-medium">Classification failed</p>
      <p className="mt-1 text-sm">{message}</p>
    </div>
  );
}
