import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:essivivi_agent/core/api_client.dart';
import 'package:essivivi_agent/core/token_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('transmet le jeton et la clé d’idempotence', () async {
    SharedPreferences.setMockInitialValues({
      'auth.access': 'acces-agent',
      'auth.refresh': 'refresh-agent',
    });
    final client = MockClient((request) async {
      expect(request.headers['Authorization'], 'Bearer acces-agent');
      expect(request.headers['Idempotency-Key'], 'cle-1');
      expect(jsonDecode(request.body)['affectation_id'], 9);
      return http.Response(
        jsonEncode({
          'id': 8,
          'point_depot': {
            'id': 3,
            'client': 7,
            'nom': 'Bar Le Palmier',
            'type': 'BAR',
            'adresse': 'Lomé',
            'latitude': '6.1',
            'longitude': '1.2',
            'actif': true,
          },
          'agent_id': 4,
          'agent_matricule': 'AG-001',
          'affectation': 9,
          'demande': 12,
          'demande_reference': 'DEM-1',
          'date_depot': '2026-12-03T11:00:00Z',
          'date_saisie': '2026-12-03T11:01:00Z',
          'lignes': <dynamic>[],
          'montant': 0,
          'montant_paye': 0,
          'reste_a_payer': 0,
          'paiements': <dynamic>[],
        }),
        201,
        headers: {'content-type': 'application/json'},
      );
    });
    final api = ApiClient(
      httpClient: client,
      tokenStorage: TokenStorage(),
      baseUrl: 'http://test/api/v1',
    );

    final data =
        await api.post(
              '/depots/',
              body: {
                'affectation_id': 9,
                'lignes': [
                  {'ligne_demande_id': 1, 'quantite': 2},
                ],
              },
              headers: {'Idempotency-Key': 'cle-1'},
            )
            as Map<String, dynamic>;

    expect(data['id'], 8);
    expect(data['demande_reference'], 'DEM-1');
  });
}
