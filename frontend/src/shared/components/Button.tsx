import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { Link, type LinkProps } from 'react-router-dom';
import { cx } from '../utils/cx';

export type ButtonVariant = 'primary' | 'secondary' | 'subtle' | 'ghost';
export type ButtonSize = 'sm' | 'md' | 'lg';

interface CommonProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  iconOnly?: boolean;
  leadingIcon?: ReactNode;
  trailingIcon?: ReactNode;
}

function classes(variant: ButtonVariant, size: ButtonSize, iconOnly: boolean, className?: string) {
  return cx(
    'rv-button',
    `rv-button--${variant}`,
    size !== 'md' && `rv-button--${size}`,
    iconOnly && 'rv-button--icon',
    className,
  );
}

export type ButtonProps = CommonProps & ButtonHTMLAttributes<HTMLButtonElement>;

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = 'secondary',
    size = 'md',
    iconOnly = false,
    leadingIcon,
    trailingIcon,
    className,
    children,
    type = 'button',
    ...rest
  },
  ref,
) {
  return (
    <button ref={ref} type={type} className={classes(variant, size, iconOnly, className)} {...rest}>
      {leadingIcon}
      {children}
      {trailingIcon}
    </button>
  );
});

export type ButtonLinkProps = CommonProps & LinkProps;

/** A router link styled as a button, for navigation actions. */
export function ButtonLink({
  variant = 'secondary',
  size = 'md',
  iconOnly = false,
  leadingIcon,
  trailingIcon,
  className,
  children,
  ...rest
}: ButtonLinkProps) {
  return (
    <Link className={classes(variant, size, iconOnly, className)} {...rest}>
      {leadingIcon}
      {children}
      {trailingIcon}
    </Link>
  );
}
