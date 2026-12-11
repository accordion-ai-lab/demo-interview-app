import { QueryClient } from '@tanstack/react-query';

const FIVE_MINUTES_MS = 5 * 60 * 1000;

export const queryClient = new QueryClient({
	defaultOptions: {
		queries: {
			// Recipes change rarely; avoid refetching on every navigation.
			staleTime: FIVE_MINUTES_MS,
			refetchOnWindowFocus: false,
			retry: false
		}
	}
});
