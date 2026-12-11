import { X } from 'lucide-react';
import { useEffect, useId, useRef, type ReactNode } from 'react';
import { cx } from '../utils/cx';
import { Button } from './Button';

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: ReactNode;
  children: ReactNode;
  variant?: 'modal' | 'drawer';
  /** Hide the visual title (it is still announced to assistive technology). */
  hideTitle?: boolean;
}

/**
 * Modal dialog built on the native <dialog> element, which provides focus
 * containment, Escape-to-close and an inert background.
 */
export function Dialog({ open, onClose, title, children, variant = 'modal', hideTitle }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      if (typeof dialog.showModal === 'function') dialog.showModal();
      else dialog.setAttribute('open', '');
    } else if (!open && dialog.open) {
      if (typeof dialog.close === 'function') dialog.close();
      else dialog.removeAttribute('open');
    }
  }, [open]);

  return (
    <dialog
      ref={ref}
      className={cx('rv-dialog', variant === 'drawer' && 'rv-dialog--drawer')}
      aria-labelledby={titleId}
      onClose={onClose}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        // Close when the backdrop (the dialog element itself) is clicked.
        if (event.target === ref.current) onClose();
      }}
    >
      <div className="rv-dialog__header">
        <h2 id={titleId} className={cx('rv-dialog__title', hideTitle && 'rv-visually-hidden')}>
          {title}
        </h2>
        <Button variant="ghost" size="sm" iconOnly aria-label="Close" onClick={onClose}>
          <X />
        </Button>
      </div>
      <div className="rv-dialog__body">{children}</div>
    </dialog>
  );
}
