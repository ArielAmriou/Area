import { useState } from 'react';
import LoginScreen from 'react-native-login-screen';
import { View, TextInput } from 'react-native'

export default function LoginPage() {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');

    return (
        <LoginScreen
            logoImageSource={require('./../../assets/images/android-icon-foreground.png')}
            onLoginPress={() => {console.log('signin')}}
            onSignupPress={() => {console.log('signup')}}
            onEmailChange={setUsername}
            loginButtonText={'Login'}
            onPasswordChange={setPassword}
        />
    );
}
