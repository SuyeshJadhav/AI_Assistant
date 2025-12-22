// config/api.js
/**
 * API Configuration
 * Central configuration for all backend API calls
 * 
 * Environment Setup:
 * - Development: Uses local server IP (set EXPO_PUBLIC_SERVER_IP in .env)
 * - Production: Uses Render backend URL (set EXPO_PUBLIC_API_BASE_URL in .env.production)
 * 
 * Example .env files:
 *   .env (local development):
 *     EXPO_PUBLIC_SERVER_IP=192.168.1.136
 *     EXPO_PUBLIC_API_BASE_URL=http://192.168.1.136:8000
 * 
 *   .env.production (production build):
 *     EXPO_PUBLIC_API_BASE_URL=https://personal-assistant-6p4h.onrender.com
 */

// Production backend URL
const PRODUCTION_API_URL = 'https://personal-assistant-6p4h.onrender.com';

export const SERVER_IP = process.env.EXPO_PUBLIC_SERVER_IP || '192.168.1.136';

// Get base URL from environment variables
// Priority:
// 1. EXPO_PUBLIC_API_BASE_URL (if set, overrides everything)
// 2. Local IP (in development)
// 3. PRODUCTION_API_URL (fallback in production)
export const API_BASE_URL = process.env.EXPO_PUBLIC_API_BASE_URL || (__DEV__
	? `http://${SERVER_IP}:8000`
	: PRODUCTION_API_URL);



export const API_KEY = process.env.EXPO_PUBLIC_API_KEY;

// API Endpoints
export const API_ENDPOINTS = {
	// Health Check
	PING: '/ping',

	// Chat & AI
	CHAT: '/chat',
	TRANSCRIBE: '/transcribe',
	PROACTIVE_QUESTION: '/proactive-question',

	// Time-Based Reminders
	REMINDERS: '/reminders',
	REMINDER_BY_ID: (id) => `/reminders/${id}`,
	COMPLETE_REMINDER: (id) => `/reminders/${id}/complete`,

	// Location-Based Reminders
	CHECK_LOCATION_REMINDERS: '/check-location-reminders',

	// Todos
	TODOS: '/todos',
	COMPLETE_TODO: '/complete-todo',

	// Profile & Personalization
	PERSONALITY_PROFILE: '/personality-profile',
	PREFERENCES: '/preferences',
	PROACTIVE_SUGGESTIONS: '/proactive-suggestions',
	UPDATE_PROFILE_FROM_DOC: '/update-profile-from-doc',

	// Stats & Monitoring
	STATS: '/stats',
	DAILY_SUMMARY: '/daily-summary',

	// Protected Endpoints (require API key)
	TOOLS: '/tools',

	// Audio
	AUDIO: (filename) => `/audio/${filename}`,
};

// Request timeout in milliseconds
export const REQUEST_TIMEOUT = 30000;

// Helper function to build full URL
export const buildUrl = (endpoint) => {
	return `${API_BASE_URL}${endpoint}`;
};

// Helper function to get headers
export const getHeaders = (includeApiKey = false) => {
	const headers = {
		'Content-Type': 'application/json',
	};

	if (includeApiKey && API_KEY) {
		headers['X-API-Key'] = API_KEY;
	}

	return headers;
};

export default {
	API_BASE_URL,
	SERVER_IP,
	API_KEY,
	API_ENDPOINTS,
	REQUEST_TIMEOUT,
	buildUrl,
	getHeaders,
};
