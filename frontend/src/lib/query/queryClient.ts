import { QueryClient } from '@tanstack/react-query';

const QUERY_RETRY_COUNT = 1;

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: QUERY_RETRY_COUNT, refetchOnWindowFocus: false },
    mutations: { retry: false },
  },
});
