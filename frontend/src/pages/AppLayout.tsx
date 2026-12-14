import { NavLink, Outlet } from 'react-router';
import { cn } from '@/lib/utils/cn';
import { ROUTES } from '@/lib/routes/routes';

const APP_NAME = 'ICD-10-CM Coding Assistant';

const NAV_ITEMS = [
  { to: ROUTES.home, label: 'Code a visit' },
  { to: ROUTES.evaluation, label: 'Evaluation' },
] as const;

export function AppLayout() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between">
          <h1 className="text-xl font-semibold tracking-tight">{APP_NAME}</h1>
          <nav aria-label="Main">
            <ul className="flex gap-2">
              {NAV_ITEMS.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end
                    className={({ isActive }) =>
                      cn(
                        'rounded-md px-3 py-1.5 text-sm font-medium',
                        isActive ? 'bg-indigo-700 text-white' : 'text-slate-700 hover:bg-slate-100',
                      )
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
