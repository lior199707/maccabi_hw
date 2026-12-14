import type { HTMLAttributes } from 'react';
import { cn } from '@/lib/utils/cn';

type CardElement = 'div' | 'article' | 'section' | 'li';

interface CardProps extends HTMLAttributes<HTMLElement> {
  as?: CardElement;
}

export function Card({ as: Component = 'div', className, ...props }: CardProps) {
  return (
    <Component
      className={cn('rounded-lg border border-slate-200 bg-white p-4 shadow-sm', className)}
      {...props}
    />
  );
}
