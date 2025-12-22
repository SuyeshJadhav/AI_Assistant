// services/chatApi.js
/**
 * Chat & AI API Service
 * Handles chat, transcription, and proactive features
 */

import apiClient from './apiClient';
import { API_ENDPOINTS } from '../config/api';

export const chatApi = {
	/**
	 * Send a chat message to the AI assistant
	 * @param {string} message - User message
	 * @param {Array} history - Conversation history
	 * @param {Object} options - Additional options (source, session_id, location, etc.)
	 * @returns {Promise<{response: string, history: Array, audio_url?: string}>}
	 */
	async sendMessage(message, history = [], options = {}) {
		const payload = {
			message,
			history,
			source: options.source || 'text',
			session_id: options.sessionId,
			home_location: options.homeLocation,
		};

		// Add location if available
		if (options.latitude && options.longitude) {
			payload.latitude = options.latitude;
			payload.longitude = options.longitude;
		}

		return await apiClient.post(API_ENDPOINTS.CHAT, payload);
	},

	/**
	 * Transcribe audio to text
	 * @param {Object} audioFile - Audio file URI and metadata
	 * @returns {Promise<{text: string}>}
	 */
	async transcribe(audioFile) {
		const formData = new FormData();
		formData.append('audio_file', {
			uri: audioFile.uri,
			name: audioFile.name || 'audio.m4a',
			type: audioFile.type || 'audio/m4a',
		});

		return await apiClient.upload(API_ENDPOINTS.TRANSCRIBE, formData);
	},

	/**
	 * Get proactive question from the assistant
	 * @returns {Promise<{has_question: boolean, question?: string}>}
	 */
	async getProactiveQuestion() {
		return await apiClient.get(API_ENDPOINTS.PROACTIVE_QUESTION);
	},

	/**
	 * Get proactive suggestions based on context
	 * @returns {Promise<{suggestions: Array, time_of_day: string, should_suggest: boolean}>}
	 */
	async getProactiveSuggestions() {
		return await apiClient.get(API_ENDPOINTS.PROACTIVE_SUGGESTIONS);
	},
};

export default chatApi;
