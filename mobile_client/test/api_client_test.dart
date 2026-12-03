import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:essivivi_client/core/api_client.dart';
import 'package:essivivi_client/core/api_exception.dart';
import 'package:essivivi_client/core/token_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('ajoute le jeton Bearer aux requêtes authentifiées', () async {
    SharedPreferences.setMockInitialValues({
      'auth.access': 'acces-initial',
      'auth.refresh': 'refresh-initial',
    });
    final tokenStorage = TokenStorage();
    final client = MockClient((request) async {
      expect(request.headers['Authorization'], 'Bearer acces-initial');
      return http.Response(
        jsonEncode({
          'count': 0,
          'next': null,
          'previous': null,
          'results': <dynamic>[],
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });
    final api = ApiClient(
      httpClient: client,
      tokenStorage: tokenStorage,
      baseUrl: 'http://test/api/v1',
    );

    final data = await api.get('/demandes/');
    expect(data['count'], 0);
  });

  test('renouvelle le jeton expiré puis rejoue la requête', () async {
    SharedPreferences.setMockInitialValues({
      'auth.access': 'acces-expire',
      'auth.refresh': 'refresh-valide',
    });
    final tokenStorage = TokenStorage();
    var demandesAppels = 0;

    final client = MockClient((request) async {
      if (request.url.path == '/api/v1/auth/refresh/') {
        expect(jsonDecode(request.body)['refresh'], 'refresh-valide');
        return http.Response(
          jsonEncode({'access': 'acces-renouvele', 'refresh': 'refresh-2'}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }

      demandesAppels += 1;
      final authorization = request.headers['Authorization'];
      if (authorization == 'Bearer acces-expire') {
        return http.Response(
          jsonEncode({'detail': 'Token is invalid or expired'}),
          401,
          headers: {'content-type': 'application/json'},
        );
      }
      expect(authorization, 'Bearer acces-renouvele');
      return http.Response(
        jsonEncode({
          'count': 1,
          'next': null,
          'previous': null,
          'results': [
            {
              'id': 1,
              'reference': 'DEM-1',
              'statut': 'SOUMISE',
              'date_soumission': '2026-12-03T09:30:00Z',
              'commentaire': '',
              'point_depot': {
                'id': 1,
                'client': 1,
                'nom': 'Bar',
                'type': 'BAR',
                'adresse': 'Lomé',
                'latitude': '6.1',
                'longitude': '1.2',
                'actif': true,
              },
              'lignes': <dynamic>[],
              'affectation_active': null,
            },
          ],
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final api = ApiClient(
      httpClient: client,
      tokenStorage: tokenStorage,
      baseUrl: 'http://test/api/v1',
    );

    final data = await api.get('/demandes/');
    expect(demandesAppels, 2);
    expect(data['count'], 1);

    final tokens = await tokenStorage.read();
    expect(tokens?.access, 'acces-renouvele');
    expect(tokens?.refresh, 'refresh-2');
  });

  test('extrait les messages d\'erreur de validation DRF', () async {
    SharedPreferences.setMockInitialValues({
      'auth.access': 'acces',
      'auth.refresh': 'refresh',
    });
    final client = MockClient((request) async {
      return http.Response(
        jsonEncode({
          'lignes': ['Au moins une ligne est requise.'],
          'point_depot_id': ['Point invalide.'],
        }),
        400,
        headers: {'content-type': 'application/json'},
      );
    });
    final api = ApiClient(
      httpClient: client,
      tokenStorage: TokenStorage(),
      baseUrl: 'http://test/api/v1',
    );

    expect(
      () => api.get('/demandes/'),
      throwsA(
        isA<ApiException>()
            .having((error) => error.statusCode, 'statusCode', 400)
            .having(
              (error) => error.message,
              'message',
              contains('Lignes : Au moins une ligne est requise.'),
            ),
      ),
    );
  });
}
