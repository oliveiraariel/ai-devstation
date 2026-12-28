import { X } from "lucide-react";
import { useRef, type ReactNode, type RefObject } from "react";

type Props = {
  dialog: RefObject<HTMLDialogElement | null>;
  title: string;
  className?: string;
  tr: (pt: string, en: string) => string;
  locked: boolean;
  onClose?: () => void;
  onDismiss?: () => void;
  status?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
};

export function WorkspaceDialog({
  dialog,
  title,
  className = "",
  tr,
  locked,
  onClose,
  onDismiss,
  status,
  actions,
  children,
}: Props) {
  const body = useRef<HTMLDivElement>(null);
  function dismiss() {
    if (locked) return;
    if (onDismiss) onDismiss();
    else dialog.current?.close();
  }
  return (
    <dialog
      ref={dialog}
      aria-label={title}
      className={`ds-workspace-dialog ${className}`}
      onCancel={(event) => {
        event.preventDefault();
        dismiss();
      }}
      onClose={() => {
        if (body.current) body.current.scrollTop = 0;
        onClose?.();
      }}
    >
      <div className="ds-window-head">
        <h2>{title}</h2>
        <button
          type="button"
          className="square"
          aria-label={tr("Fechar janela", "Close window") + " · " + title}
          disabled={locked}
          onClick={dismiss}
        >
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <div ref={body} className="ds-window-scroll">
        {children}
      </div>
      <div className="ds-window-foot">
        {status}
        {actions}
        <button type="button" disabled={locked} onClick={dismiss}>
          {tr("Fechar", "Close")}
        </button>
      </div>
    </dialog>
  );
}
