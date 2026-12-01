import { WebView } from 'react-native-webview';


export default function HomeScreen() {
    return (
        <WebView
            source={{ uri: 'https://play.reactflow.dev/' }}
            style={{ flex: 1 }}
        />
    );
}
