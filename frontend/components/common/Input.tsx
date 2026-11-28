import { type InputHTMLAttributes, type ReactNode } from "react";

export type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  hint?: string;
  error?: string;
  /** Optional control shown inside the field on the right (e.g. a show-password button). */
  trailing?: ReactNode;
};

export function Input({
  id,
  label,
  hint,
  error,
  trailing,
  className = "",
  ...props
}: InputProps) {
  const inputId = id ?? props.name ?? label.toLowerCase().replace(/\s+/g, "-");

  return (
    <div className="w-full">
      <label htmlFor={inputId} className="mb-1.5 block text-sm font-medium text-ink">
        {label}
      </label>
      <div className="relative">
        <input
          id={inputId}
          className={[
            "h-11 w-full rounded-md border bg-white px-3.5 text-sm text-ink shadow-soft outline-none transition",
            "placeholder:text-ink-subtle",
            "focus:border-brand-400 focus:ring-2 focus:ring-brand-100",
            error ? "border-danger" : "border-surface-border",
            trailing ? "pr-11" : "",
            className,
          ].join(" ")}
          aria-invalid={Boolean(error) || undefined}
          aria-describedby={
            error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined
          }
          {...props}
        />
        {trailing ? <div className="absolute inset-y-0 right-0 flex items-center pr-1.5">{trailing}</div> : null}
      </div>
      {hint && !error ? (
        <p id={`${inputId}-hint`} className="mt-1.5 text-xs text-ink-subtle">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={`${inputId}-error`} className="mt-1.5 text-xs text-danger" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
