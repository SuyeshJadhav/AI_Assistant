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

	const fetchTodos = useCallback(async () => {
		if (!serverIP) return;
		setIsLoading(true);
		try {
			const response = await fetch(`http://${serverIP}:8000/todos`);
			const responseData = response.ok ? await response.json() : { todos: [] };
			let fetchedTodos = responseData.todos || [];

			// Map to format we need
			setTodos(fetchedTodos.map((t, index) => ({
				id: t, // The endpoint returns an array of strings, so use string as ID
				title: t,
				description: 'Suggested Task',
				isPriority: index === 0, // Mock priority for the first item
			})));
		} catch (error) {
			console.error("Failed to fetch todos:", error);
		} finally {
			setIsLoading(false);
		}
	}, [serverIP]);

	useFocusEffect(
		useCallback(() => {
			fetchTodos();
		}, [fetchTodos])
	);

	const handleComplete = async (taskId) => {
		try {
			// The original implementation used POST /complete-todo
			const response = await fetch(`http://${serverIP}:8000/reminders/${taskId}/complete`, {
				method: 'PATCH',
				headers: {
					"Content-Type": "application/json",
				},
			});
			const data = await response.json();

			if (data.status === "success") {
				setTodos((prevTodos) => prevTodos.filter((task) => task.id !== taskId));
			} else {
				Alert.alert("Error", data.message || "Could not complete the task.");
				fetchTodos();
			}
		} catch (error) {
			console.error("Failed to complete task:", error);
			Alert.alert("Error", "Could not connect to the server.");
		}
	};

	const renderTodoItem = ({ item }) => (
		<View style={ [styles.todoCard, item.isPriority && styles.todoCardPriority] }>
			{item.isPriority && <View style={ styles.priorityIndicator } />}
			<View style={ styles.todoContent }>
				<View style={ [styles.iconBox, item.isPriority ? styles.iconBoxPriority : styles.iconBoxNormal] }>
					<Ionicons name={ item.isPriority ? "trending-up" : "checkmark" } size={ 24 } color={ item.isPriority ? "#7C3AED" : "#94A3B8" } />
				</View>
				<View style={ styles.todoTextContainer }>
					<Text style={ styles.todoTitle } numberOfLines={1}>{ item.title }</Text>
					<Text style={ [styles.todoDesc, item.isPriority && styles.todoDescPriority] } numberOfLines={1}>
						{item.isPriority && <Ionicons name="alert-circle" size={12} color="#7C3AED" />}
						{item.isPriority ? ` ${item.description}` : item.description}
					</Text>
				</View>
				<TouchableOpacity style={ styles.actionBtn } onPress={ () => handleComplete(item.id) }>
					<Ionicons name="checkmark-circle-outline" size={ 24 } color="#94A3B8" />
				</TouchableOpacity>
			</View>
		</View>
	);

	const priorityTasks = todos.filter(t => t.isPriority);
	const standardTasks = todos.filter(t => !t.isPriority);

	return (
		<SafeAreaView style={ styles.container } edges={ ["top", "left", "right"] }>
			<View style={ styles.header }>
				<TouchableOpacity style={ styles.headerButton }>
					<Ionicons name="chevron-back" size={ 24 } color="#0F172A" />
				</TouchableOpacity>
				<Text style={ styles.title }>Task Management</Text>
				<TouchableOpacity onPress={ fetchTodos } disabled={ isLoading } style={ styles.headerButton }>
					{ isLoading ? (
						<ActivityIndicator size="small" color="#2563EB" />
					) : (
						<Ionicons name="search" size={ 24 } color="#0F172A" />
					) }
				</TouchableOpacity>
			</View>

			<FlatList
				contentContainerStyle={ styles.listContent }
				data={[
					{ type: 'header', title: 'Proactive Alerts', icon: 'notifications', color: '#7C3AED' },
					...priorityTasks,
					{ type: 'header', title: 'Suggested for You', icon: 'sparkles', color: '#94A3B8' },
					...standardTasks,
					// Add mock suggested tasks if empty for design fidelity
					...(todos.length === 0 ? [{ id: 'mock1', title: 'Review Q3 Financial Report', description: 'Overdue - Requires Sign-off', isPriority: true }] : [])
				]}
				keyExtractor={ (item, index) => item.id ? item.id.toString() : `header-${index}` }
				renderItem={ ({ item }) => {
					if (item.type === 'header') {
						return (
							<View style={ styles.sectionHeader }>
								<Ionicons name={item.icon} size={20} color={item.color} />
								<Text style={ styles.sectionTitle }>{item.title}</Text>
							</View>
						);
					}
					return renderTodoItem({ item });
				} }
			/>
		</SafeAreaView>
	);
}

const styles = StyleSheet.create({
	container: { flex: 1, backgroundColor: "#F8F9FA" },
	header: {
		flexDirection: "row",
		justifyContent: "space-between",
		alignItems: "center",
		paddingHorizontal: 16,
		paddingVertical: 12,
		borderBottomWidth: 1,
		borderBottomColor: "#E2E8F0",
		backgroundColor: 'rgba(255,255,255,0.8)'
	},
	headerButton: {
		width: 40,
		height: 40,
		borderRadius: 20,
		backgroundColor: '#F1F5F9',
		alignItems: 'center',
		justifyContent: 'center',
	},
	title: { fontFamily: 'Inter_600SemiBold', fontSize: 18, color: '#0F172A' },
	listContent: {
		padding: 16,
		paddingBottom: 100, // For bottom tabs
	},
	sectionHeader: {
		flexDirection: 'row',
		alignItems: 'center',
		marginTop: 24,
		marginBottom: 12,
		gap: 8,
	},
	sectionTitle: {
		fontFamily: 'Inter_500Medium',
		fontSize: 16,
		color: '#0F172A',
	},
	todoCard: {
		backgroundColor: "#FFFFFF",
		borderRadius: 16,
		borderWidth: 1,
		borderColor: "#E2E8F0",
		marginBottom: 12,
		overflow: 'hidden',
		shadowColor: '#000',
		shadowOffset: { width: 0, height: 2 },
		shadowOpacity: 0.05,
		shadowRadius: 4,
		elevation: 2,
	},
	todoCardPriority: {
		borderColor: 'rgba(124,58,237,0.3)',
	},
	priorityIndicator: {
		position: 'absolute',
		left: 0,
		top: 0,
		bottom: 0,
		width: 4,
		backgroundColor: '#7C3AED',
		shadowColor: '#7C3AED',
		shadowOffset: { width: 0, height: 0 },
		shadowOpacity: 0.8,
		shadowRadius: 8,
	},
	todoContent: {
		flexDirection: 'row',
		alignItems: 'center',
		padding: 16,
		gap: 16,
	},
	iconBox: {
		width: 48,
		height: 48,
		borderRadius: 12,
		alignItems: 'center',
		justifyContent: 'center',
	},
	iconBoxPriority: {
		backgroundColor: 'rgba(124,58,237,0.1)',
	},
	iconBoxNormal: {
		backgroundColor: '#F8F9FA',
		borderWidth: 2,
		borderColor: '#E2E8F0',
	},
	todoTextContainer: {
		flex: 1,
	},
	todoTitle: {
		fontFamily: 'Inter_500Medium',
		fontSize: 16,
		color: '#0F172A',
		marginBottom: 4,
	},
	todoDesc: {
		fontFamily: 'Inter_400Regular',
		fontSize: 14,
		color: '#94A3B8',
	},
	todoDescPriority: {
		color: '#7C3AED',
	},
	actionBtn: {
		width: 40,
		height: 40,
		alignItems: 'center',
		justifyContent: 'center',
		borderRadius: 20,
		backgroundColor: '#F8F9FA',
	}
});
