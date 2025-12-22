// services/apiClient.js
/**
 * Base API Client
 * Handles all HTTP requests with error handling and timeout
 */

import { API_BASE_URL, REQUEST_TIMEOUT, getHeaders } from '../config/api';

class ApiClient {
	constructor() {
		this.baseURL = API_BASE_URL;
		this.timeout = REQUEST_TIMEOUT;
	}

	/**
	 * Make a fetch request with timeout and error handling
	 */
	async request(endpoint, options = {}) {
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), this.timeout);

		try {
			const url = `${this.baseURL}${endpoint}`;
			const config = {
				...options,
				signal: controller.signal,
				headers: {
					...getHeaders(options.requiresAuth),
					...options.headers,
				},
			};

			const response = await fetch(url, config);
			clearTimeout(timeoutId);

			// Handle non-JSON responses (like audio files)
			const contentType = response.headers.get('content-type');
			if (contentType && contentType.includes('application/json')) {
				const data = await response.json();

				if (!response.ok) {
					throw new Error(data.detail || `HTTP ${response.status}: ${response.statusText}`);
				}

				return data;
			} else {
				// Return raw response for non-JSON (e.g., audio files)
				if (!response.ok) {
					throw new Error(`HTTP ${response.status}: ${response.statusText}`);
				}
				return response;
			}
		} catch (error) {
			clearTimeout(timeoutId);

			if (error.name === 'AbortError') {
				throw new Error('Request timeout - please check your connection');
			}

			throw error;
		}
	}

	/**
	 * GET request
	 */
	async get(endpoint, options = {}) {
		return this.request(endpoint, {
			...options,
			method: 'GET',
		});
	}

	/**
	 * POST request
	 */
	async post(endpoint, data, options = {}) {
		return this.request(endpoint, {
			...options,
			method: 'POST',
			body: JSON.stringify(data),
		});
	}

	/**
	 * PUT request
	 */
	async put(endpoint, data, options = {}) {
		return this.request(endpoint, {
			...options,
			method: 'PUT',
			body: JSON.stringify(data),
		});
	}

	/**
	 * PATCH request
	 */
	async patch(endpoint, data, options = {}) {
		return this.request(endpoint, {
			...options,
			method: 'PATCH',
			body: data ? JSON.stringify(data) : undefined,
		});
	}

	/**
	 * DELETE request
	 */
	async delete(endpoint, options = {}) {
		return this.request(endpoint, {
			...options,
			method: 'DELETE',
		});
	}

	/**
	 * Upload file (multipart/form-data)
	 */
	async upload(endpoint, formData, options = {}) {
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), this.timeout);

		try {
			const url = `${this.baseURL}${endpoint}`;
			const response = await fetch(url, {
				method: 'POST',
				body: formData,
				signal: controller.signal,
				headers: {
					// Don't set Content-Type for FormData - browser will set it with boundary
					...(options.requiresAuth && { 'X-API-Key': getHeaders(true)['X-API-Key'] }),
					...options.headers,
				},
			});

			clearTimeout(timeoutId);

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || `HTTP ${response.status}: ${response.statusText}`);
			}

			return data;
		} catch (error) {
			clearTimeout(timeoutId);

			if (error.name === 'AbortError') {
				throw new Error('Upload timeout - please check your connection');
			}

			throw error;
		}
	}
}

// Export singleton instance
export default new ApiClient();
