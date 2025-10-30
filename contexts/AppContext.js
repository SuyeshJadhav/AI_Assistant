import AsyncStorage from "@react-native-async-storage/async-storage";
import { useEffect, useState } from "react";
import React from "react";

export const AppContext = React.createContext();

export const AppProvider = ({ children }) => {
	const [serverIP, setServerIP] = useState(process.env.EXPO_PUBLIC_SERVER_IP)
	const [serverStatus, setServerStatus] = useState('unknown');

	const checkServerStatus = async (ip) => {
		if (!ip) {
			setServerStatus('offline');
			return
		}
		setServerStatus('checking');
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), 3000);
		try {
			const response = await fetch(`http://${ip}:8000/ping`, {
				method: 'GET',
				signal: controller.signal
			});
			if (response.status === 200) {
				setServerStatus('online');
			} else {
				setServerStatus('offline');
			}
		} catch (error) {
			if (error.name === 'AbortError') {
				console.error('Ping failed due to timeout!');
			} else {
				console.error('Ping failed!', error);
			}
			setServerStatus('offline');
		} finally {
			clearTimeout(timeoutId);
		}
	}


	useEffect(() => {
		// Load the saved IP from storage when the app starts
		const loadIP = async () => {
			const ip = await AsyncStorage.getItem('serverIP');
			if (ip) {
				setServerIP(ip);
			} else {
				// Fallback to the .env variable if nothing is saved
				setServerIP(process.env.EXPO_PUBLIC_SERVER_IP || '');
				await checkServerStatus(ip || process.env.EXPO_PUBLIC_SERVER_IP);
			}
		};
		loadIP();
	}, [])

	const saveServerIP = async (ip) => {
		// Save the IP to both state and persistent storage
		await AsyncStorage.setItem('serverIP', ip);
		setServerIP(ip);
		await checkServerStatus(ip);
	}

	return (
		<AppContext.Provider value={ { serverIP, saveServerIP, serverStatus, checkServerStatus } }>
			{ children }
		</AppContext.Provider>
	);
}