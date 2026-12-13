function OrDivider() {
  return (
    <div aria-hidden="true" className="flex items-center gap-3">
      <span className="h-px flex-1 bg-separator" />
      <span className="text-sm text-muted">or</span>
      <span className="h-px flex-1 bg-separator" />
    </div>
  );
}

export default OrDivider;
