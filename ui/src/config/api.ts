/**
 * API Configuration
 *
 * Centralized configuration for API endpoints and URLs.
 * All service modules should import from here rather than constructing their own clients.
 */

import { ApiClient } from '@/services/api/client';

/** Origin of the API (e.g. "http://localhost:8100"). Also serves the bundled sample recipe site. */
export const API_ORIGIN = ((import.meta.env.VITE_API_URL as string) || 'http://localhost:8100').replace(/\/$/, '');

/** Versioned API base URL */
export const API_BASE_URL = `${API_ORIGIN}/api/v1`;

export const SAMPLE_SITE_URL = `${API_ORIGIN}/sample-site`;

export const apiClient = new ApiClient(API_BASE_URL);
