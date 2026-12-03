import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'app.dart';
import 'core/api_client.dart';
import 'core/token_storage.dart';
import 'services/auth_service.dart';
import 'services/catalogue_service.dart';
import 'services/demande_service.dart';
import 'services/depot_service.dart';
import 'state/auth_state.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();

  final tokenStorage = TokenStorage();
  final apiClient = ApiClient(tokenStorage: tokenStorage);
  final authService = AuthService(
    apiClient: apiClient,
    tokenStorage: tokenStorage,
  );
  final authState = AuthState(
    authService: authService,
    tokenStorage: tokenStorage,
  );
  apiClient.onUnauthorized = authState.handleSessionExpired;

  runApp(
    MultiProvider(
      providers: [
        Provider<ApiClient>.value(value: apiClient),
        Provider<CatalogueService>(
          create: (_) => CatalogueService(apiClient: apiClient),
        ),
        Provider<DemandeService>(
          create: (_) => DemandeService(apiClient: apiClient),
        ),
        Provider<DepotService>(
          create: (_) => DepotService(apiClient: apiClient),
        ),
        ChangeNotifierProvider<AuthState>.value(value: authState),
      ],
      child: const EssiviviAgentApp(),
    ),
  );

  authState.bootstrap();
}
