import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:essivivi_client/core/api_client.dart';
import 'package:essivivi_client/core/token_storage.dart';
import 'package:essivivi_client/screens/login_screen.dart';
import 'package:essivivi_client/services/auth_service.dart';
import 'package:essivivi_client/state/auth_state.dart';
import 'package:essivivi_client/theme.dart';

void main() {
  testWidgets('affiche le formulaire de connexion', (tester) async {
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
    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Se connecter'), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
  });
}
