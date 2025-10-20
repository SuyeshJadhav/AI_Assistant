import AsyncStorage from "@react-native-async-storage/async-storage";
import { useEffect, useState } from "react";
import React from "react";

export const AppContext = React.createContext();

export const AppProvider = ({ children }) => {
	const [serverIP, setServerIP] = useState(process.env.EXPO_PUBLIC_SERVER_IP)

	useEffect(() => {
		// Load the saved IP from storage when the app starts
		const loadIP = async () => {
			const ip = await AsyncStorage.getItem('serverIP');
			if (ip) {
				setServerIP(ip);
			} else {
				// Fallback to the .env variable if nothing is saved
				setServerIP(process.env.EXPO_PUBLIC_SERVER_IP || '');
			}
		};
		loadIP();
	}, [])

	const saveServerIP = async (ip) => {
		// Save the IP to both state and persistent storage
		await AsyncStorage.setItem('serverIP', ip);
		setServerIP(ip);
	}

	return (
		<AppContext.Provider value={ { serverIP, saveServerIP } }>
			{ children }
		</AppContext.Provider>
	);
}