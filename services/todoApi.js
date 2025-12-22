// services/todoApi.js
/**
 * Todo API Service
 * Handles todo-related API calls
 */

import apiClient from './apiClient';
import { API_ENDPOINTS } from '../config/api';

export const todoApi = {
	/**
	 * Get all pending todos
	 * @returns {Promise<{todos: Array}>}
	 */
	async getAll() {
		return await apiClient.get(API_ENDPOINTS.TODOS);
	},

	/**
	 * Mark a todo as complete
	 * @param {string} task - Task description
	 * @returns {Promise<{message: string}>}
	 */
	async complete(task) {
		return await apiClient.post(API_ENDPOINTS.COMPLETE_TODO, { task });
	},
};

export default todoApi;
