export class ApiError extends Error {
	status: number;

	constructor(message: string, status: number) {
		super(message);
		this.name = 'ApiError';
		this.status = status;
	}
}

/** Minimal JSON-over-fetch client. Throws ApiError for non-2xx responses. */
export class ApiClient {
	constructor(private readonly baseUrl: string) {}

	get<T>(path: string, params?: Record<string, string | number | boolean | undefined>): Promise<T> {
		const query = new URLSearchParams();

		Object.entries(params ?? {}).forEach(([key, value]) => {
			if (value !== undefined && value !== '' && value !== false) {
				query.set(key, String(value));
			}
		});

		const suffix = query.toString() ? `?${query.toString()}` : '';

		return this.request<T>('GET', `${path}${suffix}`);
	}

	post<T>(path: string, body?: unknown): Promise<T> {
		return this.request<T>('POST', path, body);
	}

	patch<T>(path: string, body?: unknown): Promise<T> {
		return this.request<T>('PATCH', path, body);
	}

	delete(path: string): Promise<void> {
		return this.request<void>('DELETE', path);
	}

	private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
		const response = await fetch(`${this.baseUrl}${path}`, {
			method,
			headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
			body: body === undefined ? undefined : JSON.stringify(body)
		});

		if (!response.ok) {
			let message = `Request failed (${response.status})`;

			try {
				const payload = await response.json();

				if (typeof payload?.detail === 'string') {
					message = payload.detail;
				}
			}
			catch {
				// Non-JSON error body; keep the generic message.
			}

			throw new ApiError(message, response.status);
		}

		if (response.status === 204) {
			return undefined as T;
		}

		return (await response.json()) as T;
	}
}
