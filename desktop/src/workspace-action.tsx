import { useId, useState, type ComponentProps } from "react";
import type { LucideIcon } from "lucide-react";

type Props = ComponentProps<"button"> & { icon: LucideIcon; help: string };

export function WorkspaceAction({ icon: Icon, help, children, ...props }: Props) {
  const id = useId();
  const [dismissed, dismiss] = useState(false);
  return (
    <span className="oc-action" data-dismissed={dismissed}
      onMouseEnter={() => dismiss(false)} onFocus={() => dismiss(false)}
      onKeyDown={event => { if (event.key === "Escape") dismiss(true); }}>
      <button type="button" aria-describedby={id} {...props}>
        <Icon size={16} aria-hidden="true" />
        <span>{children}</span>
      </button>
      <span id={id} role="tooltip">{help}</span>
    </span>
  );
}
