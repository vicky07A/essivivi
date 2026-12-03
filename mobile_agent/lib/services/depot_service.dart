import '../core/api_client.dart';
import '../models/demande.dart';
import '../models/depot.dart';
import '../models/paginated.dart';
import '../models/paiement.dart';

class DepotService {
  DepotService({required this.apiClient});

  final ApiClient apiClient;

  Future<Paginated<Depot>> fetchDepots({
    int page = 1,
    int? demandeId,
    int? affectationId,
  }) async {
    final query = <String, String>{'page': '$page'};
    if (demandeId != null) {
      query['demande'] = '$demandeId';
    }
    if (affectationId != null) {
      query['affectation'] = '$affectationId';
    }

    final data =
        await apiClient.get('/depots/', query: query) as Map<String, dynamic>;

    return Paginated.fromJson(data, Depot.fromJson);
  }

  Future<Depot> fetchDepot(int id) async {
    final data = await apiClient.get('/depots/$id/') as Map<String, dynamic>;
    return Depot.fromJson(data);
  }

  Future<Depot> enregistrerDepotLie({
    required int affectationId,
    required List<NouvelleLigneDepot> lignes,
    required String cleIdempotence,
    DateTime? dateDepot,
  }) async {
    final body = <String, dynamic>{
      'affectation_id': affectationId,
      'lignes': lignes.map((ligne) => ligne.toJson()).toList(),
    };
    if (dateDepot != null) {
      body['date_depot'] = dateDepot.toUtc().toIso8601String();
    }

    final data =
        await apiClient.post(
              '/depots/',
              body: body,
              headers: {'Idempotency-Key': cleIdempotence},
            )
            as Map<String, dynamic>;

    return Depot.fromJson(data);
  }

  Future<Depot> enregistrerVenteDirecte({
    required int pointDepotId,
    required List<NouvelleLigneVenteDirecte> lignes,
    required String cleIdempotence,
    DateTime? dateDepot,
  }) async {
    final body = <String, dynamic>{
      'point_depot_id': pointDepotId,
      'lignes': lignes.map((ligne) => ligne.toJson()).toList(),
    };
    if (dateDepot != null) {
      body['date_depot'] = dateDepot.toUtc().toIso8601String();
    }

    final data =
        await apiClient.post(
              '/depots/',
              body: body,
              headers: {'Idempotency-Key': cleIdempotence},
            )
            as Map<String, dynamic>;

    return Depot.fromJson(data);
  }

  Future<Paiement> encaisser({
    required int depotId,
    required int montant,
    required String mode,
    required String reference,
    required String cleIdempotence,
  }) async {
    final data =
        await apiClient.post(
              '/depots/$depotId/paiements/',
              body: {
                'montant': montant,
                'mode': mode,
                'reference': reference,
              },
              headers: {'Idempotency-Key': cleIdempotence},
            )
            as Map<String, dynamic>;

    return Paiement.fromJson(data);
  }
}
