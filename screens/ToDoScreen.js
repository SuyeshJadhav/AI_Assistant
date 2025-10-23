import React, { useState, useContext, useEffect } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import { AppContext } from '../contexts/AppContext';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';

export default function ToDoScreen() {
	const { serverIP } = useContext(AppContext);
	const [todos, setTodos] = useState([]);
	const [isLoading, setIsLoading] = useState(false);
	const TODOS_URL = `http://${serverIP}:8000/todos`;

	// Function to fetch todos from the server
	const fetchTodos = async () => {
		if (!serverIP) {
			Alert.alert("Error", "Server IP is not set. Please set it in Settings.");
			return;
		}
		setIsLoading(true);
		try {
			const response = await fetch(TODOS_URL);
			const data = await response.json();
			setTodos(data.todos || []);
		} catch (error) {
			console.error("Failed to fetch todos:", error);
			Alert.alert("Error", "Could not connect to the server to fetch to-dos.");
		} finally {
			setIsLoading(false);
		}
	};

	// Fetch todos when the screen first loads
	useEffect(() => {
		fetchTodos();
	}, [serverIP]);

	return (
		<SafeAreaView style={ styles.container } edges={ ['top', 'left', 'right'] }>
			<View style={ styles.header }>
				<Text style={ styles.title }>Your To-Do List</Text>
				<TouchableOpacity onPress={ fetchTodos } disabled={ isLoading }>
					<Ionicons name={ isLoading ? "refresh-outline" : "refresh" } size={ 24 } color="#007AFF" />
				</TouchableOpacity>
			</View>

			<FlatList
				data={ todos }
				keyExtractor={ (item, index) => index.toString() }
				renderItem={ ({ item }) => (
					<View style={ styles.todoItem }>
						<Text style={ styles.todoText }>{ item }</Text>
					</View>
				) }
				ListEmptyComponent={ () => (
					!isLoading && <Text style={ styles.emptyText }>Your to-do list is empty.</Text>
				) }
				onRefresh={ fetchTodos }
				refreshing={ isLoading }
			/>
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: { flex: 1, backgroundColor: '#f5f5f5' },
	header: {
		flexDirection: 'row',
		justifyContent: 'space-between',
		alignItems: 'center',
		padding: 20,
		borderBottomWidth: 1,
		borderBottomColor: '#ddd',
	},
	title: { fontSize: 24, fontWeight: 'bold' },
	todoItem: {
		backgroundColor: 'white',
		padding: 20,
		borderBottomWidth: 1,
		borderBottomColor: '#eee',
	},
	todoText: { fontSize: 16 },
	emptyText: { textAlign: 'center', marginTop: 50, fontSize: 16, color: 'gray' },
});