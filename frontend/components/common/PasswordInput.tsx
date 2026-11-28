"use client";

import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Input, type InputProps } from "./Input";

/** Password field with a show/hide ("eye") button. */
export function PasswordInput(props: Omit<InputProps, "type" | "trailing">) {
  const [visible, setVisible] = useState(false);
  const inputId = props.id ?? props.name ?? props.label.toLowerCase().replace(/\s+/g, "-");
  const action = visible ? "Hide password" : "Show password";

  return (
    <Input
      {...props}
      type={visible ? "text" : "password"}
      // Visible passwords must not be offered to the browser's autocorrect / spellcheck dictionaries.
      autoCapitalize="none"
      autoCorrect="off"
      spellCheck={false}
      trailing={
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={action}
          aria-pressed={visible}
          aria-controls={inputId}
          title={action}
          disabled={props.disabled}
          className="flex h-8 w-8 items-center justify-center rounded-md text-ink-subtle transition hover:bg-brand-50 hover:text-navy focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {visible ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
        </button>
      }
    />
  );
}
