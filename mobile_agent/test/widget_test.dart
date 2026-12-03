import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:essivivi_agent/core/api_client.dart';
import 'package:essivivi_agent/core/token_storage.dart';
import 'package:essivivi_agent/screens/login_screen.dart';
import 'package:essivivi_agent/services/auth_service.dart';
import 'package:essivivi_agent/state/auth_state.dart';
import 'package:essivivi_agent/theme.dart';

void main() {
  testWidgets('affiche le formulaire de connexion agent', (tester) async {
    final tokenStorage = TokenStorage();
    final apiClient = ApiClient(
      tokenStorage: tokenStorage,
      baseUrl: 'http://localhost/api/v1',
    );
    final authState = AuthState(
      authService: AuthService(
        apiClient: apiClient,
        tokenStorage: tokenStorage,
      ),
      tokenStorage: tokenStorage,
    );

    await tester.pumpWidget(
      ChangeNotifierProvider<AuthState>.value(
        value: authState,
        child: MaterialApp(theme: AppTheme.light, home: const LoginScreen()),
      ),
    );

    expect(find.text('ESSIVIVI'), findsOneWidget);
    expect(find.text('Espace agent'), findsOneWidget);
    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Se connecter'), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
  });
}
