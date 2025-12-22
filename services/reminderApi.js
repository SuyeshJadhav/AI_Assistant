// services/reminderApi.js
/**
 * Time-Based Reminder API Service
 * Handles all reminder-related API calls
 */

import apiClient from './apiClient';
import { API_ENDPOINTS } from '../config/api';

export const reminderApi = {
	/**
	 * Get all pending reminders
	 * @returns {Promise<{reminders: Array, count: number}>}
	 */
	async getAll() {
		return await apiClient.get(API_ENDPOINTS.REMINDERS);
	},

	/**
	 * Create a new time-based reminder
	 * @param {string} task - Task description
	 * @param {string} datetime - Natural language datetime (e.g., "tomorrow at 3pm")
	 * @returns {Promise<{status: string, message: string}>}
	 */
	async create(task, datetime) {
		return await apiClient.post(API_ENDPOINTS.REMINDERS, {
			task,
			datetime,
		});
	},

	/**
	 * Cancel a specific reminder
	 * @param {number} reminderId - Reminder ID
	 * @returns {Promise<{status: string, message: string}>}
	 */
	async cancel(reminderId) {
		return await apiClient.delete(API_ENDPOINTS.REMINDER_BY_ID(reminderId));
	},

	/**
	 * Mark a reminder as completed
	 * @param {number} reminderId - Reminder ID
	 * @returns {Promise<{status: string, message: string}>}
	 */
	async complete(reminderId) {
		return await apiClient.patch(API_ENDPOINTS.COMPLETE_REMINDER(reminderId));
	},
};

export default reminderApi;
