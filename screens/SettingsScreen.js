import { useContext, useState } from "react";
import { ActivityIndicator, Alert, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { AppContext } from "../contexts/AppContext";

export default function SettingsScreen() {
	const { serverIP, saveServerIP, checkServerStatus } = useContext(AppContext);
	const [tempIP, setTempIP] = useState(serverIP);

	const handleSave = () => {
		saveServerIP(tempIP);
		Alert.alert('Saved!', 'The server IP address has been updated.')
	}

	const StatusIndicator = () => {
		const { serverStatus } = useContext(AppContext);

		if (serverStatus === 'checking') {
			return (
				<View style={ styles.statusContainer }>
					<ActivityIndicator size="small" color="#aaa" />
					<Text style={ styles.statusText }>Checking server status...</Text>
				</View>
			)
		}

		const color = serverStatus === 'online' ? '#28a745' : '#dc3545';
		const text = serverStatus === 'online' ? 'Online' : 'Offline';

		return (
			<View style={ styles.statusContainer }>
				<View style={ [styles.statusDot, { backgroundColor: color }] } />
				<Text style={ [styles.statusText, { color: color }] }>{ text }</Text>
			</View >
		)
	}
	return (
		<View style={ styles.container }>
			<View style={ styles.header }>
				<Text style={ styles.title }>Server Settings</Text>
				<StatusIndicator />
			</View>
			<Text style={ styles.label }>Enter your local server IP address:</Text>
			<TextInput
				style={ styles.input }
				value={ tempIP }
				onChangeText={ setTempIP }
				placeholder="e.g., 192.168.1.108"
				autoCapitalize="none"
				autoCorrect={ false }
			/>
			<TouchableOpacity style={ styles.button } onPress={ handleSave }>
				<Text style={ styles.buttonText }>Save</Text>
			</TouchableOpacity>
			<TouchableOpacity style={ styles.checkButton } onPress={ () => checkServerStatus(tempIP) }>
				<Text style={ styles.checkButtonText }>Check Status</Text>
			</TouchableOpacity>
		</View>
	);
}

const styles = StyleSheet.create({
	container: { flex: 1, padding: 20, backgroundColor: '#f5f5f5' },
	title: { fontSize: 24, fontWeight: 'bold', marginBottom: 20, textAlign: 'center' },
	label: { fontSize: 16, marginBottom: 10, color: '#333' },
	statusContainer: {
		flexDirection: 'row',
		alignItems: 'center',
		marginTop: 10,
	},
	statusDot: {
		width: 10,
		height: 10,
		borderRadius: 5,
		marginRight: 8,
	},
	statusText: {
		fontSize: 16,
		color: '#666',
	},
	input: {
		backgroundColor: 'white',
		borderWidth: 1,
		borderColor: '#ccc',
		borderRadius: 8,
		padding: 15,
		fontSize: 16,
		marginBottom: 20,
	},
	button: {
		backgroundColor: '#007AFF',
		padding: 15,
		borderRadius: 8,
		alignItems: 'center',
	},
	buttonText: { color: 'white', fontSize: 16, fontWeight: 'bold' },
	checkButton: {
		marginTop: 15,
		alignItems: 'center',
	},
	checkButtonText: {
		color: '#007AFF',
		fontSize: 14,
	},
});