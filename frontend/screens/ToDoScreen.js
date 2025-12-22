import { useState, useContext, useCallback } from "react";
import {
	View,
	Text,
	StyleSheet,
	FlatList,
	TouchableOpacity,
	Alert,
	ActivityIndicator,
} from "react-native";
import { AppContext } from "../contexts/AppContext";
import { Ionicons } from "@expo/vector-icons";
import { useFocusEffect } from "@react-navigation/native";
import { SafeAreaView } from "react-native-safe-area-context";

export default function ToDoScreen() {
	const { serverIP } = useContext(AppContext);
	const [todos, setTodos] = useState([]);
	const [isLoading, setIsLoading] = useState(false);
	const TODOS_URL = `http://${serverIP}:8000/todos`;
	const COMPLETE_TODO_URL = `http://${serverIP}:8000/complete-todo`;

	// Function to fetch todos from the server
	const fetchTodos = useCallback(async () => {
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
	}, [TODOS_URL]);

	// Fetch todos when the screen first loads
	// useEffect(() => {
	// 	fetchTodos();
	// }, [serverIP]);

	useFocusEffect(
		useCallback(() => {
			fetchTodos();
		}, [fetchTodos])
	);

	const handleComplete = async (taskToComplete) => {
		try {
			const response = await fetch(COMPLETE_TODO_URL, {
				method: "POST",
				headers: {
					"Content-Type": "application/json",
				},
				body: JSON.stringify({ task: taskToComplete }),
			});
			const data = await response.json();

			if (data.status === "success") {
				setTodos((prevTodos) =>
					prevTodos.filter((task) => task !== taskToComplete)
				);
			} else {
				console.error(
					"Failed to complete task: " + (data.message || "Unknown error")
				);
				Alert.alert("Error", data.message || "Could not complete the task.");
				fetchTodos();
			}
		} catch (error) {
			console.error("Failed to complete task:", error);
			Alert.alert("Error", "Could not connect to the server.");
		}
	};

	// Render each todo item
	const renderTodoItem = ({ item }) => (
		<TouchableOpacity
			style={ styles.todoItem }
			onPress={ () => handleComplete(item) }
		>
			<Ionicons
				name="ellipse-outline"
				size={ 24 }
				color="#007AFF"
				style={ styles.icon }
			/>
			<Text style={ styles.todoText }>{ item }</Text>
		</TouchableOpacity>
	);

	return (
		<SafeAreaView style={ styles.container } edges={ ["top", "left", "right"] }>
			<View style={ styles.header }>
				<Text style={ styles.title }>Your To-Do List</Text>
				<TouchableOpacity onPress={ fetchTodos } disabled={ isLoading }>
					{/* Show a spinner while loading */ }
					{ isLoading ? (
						<ActivityIndicator size="small" color="#007AFF" />
					) : (
						<Ionicons name={ "refresh" } size={ 24 } color="#007AFF" />
					) }
				</TouchableOpacity>
			</View>

			<FlatList
				data={ todos }
				keyExtractor={ (item) => item.toString() }
				renderItem={ renderTodoItem }
				ListEmptyComponent={ () =>
					!isLoading && (
						<Text style={ styles.emptyText }>Your to-do list is empty.</Text>
					)
				}
			/>
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: { flex: 1, backgroundColor: "#f5f5f5" },
	header: {
		flexDirection: "row",
		justifyContent: "space-between",
		alignItems: "center",
		padding: 20,
		borderBottomWidth: 1,
		borderBottomColor: "#ddd",
	},
	title: { fontSize: 24, fontWeight: "bold" },
	todoItem: {
		backgroundColor: "white",
		padding: 20,
		borderBottomWidth: 1,
		borderBottomColor: "#eee",
		flexDirection: "row",
		alignItems: "center",
	},
	icon: {
		marginRight: 15,
	},
	todoText: { fontSize: 16, flex: 1 },
	emptyText: {
		textAlign: "center",
		marginTop: 50,
		fontSize: 16,
		color: "gray",
	},
});
