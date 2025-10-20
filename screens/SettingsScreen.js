import { useContext, useState } from "react";
import { Alert, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { AppContext } from "../contexts/AppContext";

export default function SettingsScreen() {
	const { serverIP, saveServerIP } = useContext(AppContext);
	const [tempIP, setTempIP] = useState(serverIP);

	const handleSave = () => {
		saveServerIP(tempIP);
		Alert.alert('Saved!', 'The server IP address has been updated.')
	}

	return (
		<View style={ styles.container }>
			<Text style={ styles.title }>Server Settings</Text>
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
		</View>
	);
}

const styles = StyleSheet.create({
	container: { flex: 1, padding: 20, backgroundColor: '#f5f5f5' },
	title: { fontSize: 24, fontWeight: 'bold', marginBottom: 20, textAlign: 'center' },
	label: { fontSize: 16, marginBottom: 10, color: '#333' },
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
});