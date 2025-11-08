import { useContext, useState } from "react";
import { ActivityIndicator, Alert, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { AppContext } from "../contexts/AppContext";

export default function SettingsScreen() {
	const { serverIP, saveServerIP, checkServerStatus, homeLocation, saveHomeLocation } = useContext(AppContext);
	const [tempIP, setTempIP] = useState(serverIP);
	const [tempLocation, setTempLocation] = useState(homeLocation);
	const [profileDoc, setProfileDoc] = useState('');
	const [isIngesting, setIsIngesting] = useState(false);

	const handleSaveIP = () => {
		saveServerIP(tempIP);
		Alert.alert('Saved!', 'The server IP address has been updated.')
	}

	const handleSaveLocation = () => {
		saveHomeLocation(tempLocation);
		Alert.alert('Saved!', 'The home location has been updated.')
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

	const handleSaveProfile = async () => {
		if (profileDoc.trim() == '') {
			Alert.alert('Empty', 'Please paste your profile text first.')
			return
		}
		setIsIngesting(true)
		try {
			const response = await fetch(`http://${serverIP}:8000/update-profile-from-doc`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ document: profileDoc }),
			})
			const data = await response.json()

			if (data.status === 'success') {
				Alert.alert('Profile Saved!', data.message)
				setProfileDoc('')
			} else {
				Alert.alert('Error', data.message)
			}
		} catch (error) {
			Alert.alert('Connection Error', 'could not reach the server to save your profile.')
		} finally {
			setIsIngesting(false)
		}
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
			<TouchableOpacity style={ styles.button } onPress={ handleSaveIP }>
				<Text style={ styles.buttonText }>Save Server IP</Text>
			</TouchableOpacity>

			<Text style={ [styles.label, { marginTop: 20 }] }>Enter your home location:</Text>
			<TextInput
				style={ styles.input }
				value={ tempLocation }
				onChangeText={ setTempLocation }
				placeholder="e.g., Raleigh, NC"
			/>
			<TouchableOpacity style={ styles.button } onPress={ handleSaveLocation }>
				<Text style={ styles.buttonText }>Save Home Location</Text>
			</TouchableOpacity>

			<Text style={ [styles.label, { marginTop: 20 }] }>Seed Your Profile:</Text>
			<Text style={ styles.subLabel }>Paste a document about yourself (your job, family, allergies, preferences, etc.)</Text>
			<TextInput
				style={ [styles.input, styles.profileInput] } // Use new style
				value={ profileDoc }
				onChangeText={ setProfileDoc }
				placeholder="e.g., I am a software engineer. My son, Leo, plays baseball..."
				multiline={ true } // <-- Allow multiple lines
				editable={ !isIngesting }
			/>
			<TouchableOpacity
				style={ [styles.button, isIngesting && styles.disabledButton] }
				onPress={ handleSaveProfile }
				disabled={ isIngesting }
			>
				<Text style={ styles.buttonText }>
					{ isIngesting ? 'Saving Profile...' : 'Save Profile' }
				</Text>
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
		marginBottom: 10,
	},
	profileInput: {
		height: 110,
		textAlignVertical: 'top',
		paddingTop: 15,
	},
	subLabel: {
		fontSize: 14,
		color: '#666',
		marginBottom: 10,
	},
	button: {
		backgroundColor: '#007AFF',
		padding: 15,
		borderRadius: 8,
		alignItems: 'center',
		marginBottom: 10,
	},
	disabledButton: {
		backgroundColor: '#b5b5b5',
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