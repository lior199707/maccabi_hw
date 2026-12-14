import { createBrowserRouter } from 'react-router';
import { ROUTES } from '@/lib/routes/routes';
import { AppLayout } from '@/pages/AppLayout';
import { CaseCodingPage } from '@/pages/CaseCodingPage';
import { EvaluationPage } from '@/pages/EvaluationPage';

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: ROUTES.home, element: <CaseCodingPage /> },
      { path: ROUTES.evaluation, element: <EvaluationPage /> },
    ],
  },
]);
