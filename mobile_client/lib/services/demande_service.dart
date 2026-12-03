import '../core/api_client.dart';
import '../models/demande.dart';
import '../models/paginated.dart';

class DemandeService {
  DemandeService({required this.apiClient});

  final ApiClient apiClient;

  Future<Paginated<Demande>> fetchDemandes({
    String? statut,
    int page = 1,
  }) async {
    final query = <String, String>{'page': '$page'};
    if (statut != null && statut.isNotEmpty) {
      query['statut'] = statut;
    }

    final data =
        await apiClient.get('/demandes/', query: query) as Map<String, dynamic>;

    return Paginated.fromJson(data, Demande.fromJson);
  }

  Future<Demande> fetchDemande(int id) async {
    final data = await apiClient.get('/demandes/$id/') as Map<String, dynamic>;
    return Demande.fromJson(data);
  }

  Future<Demande> creerDemande({
    required int pointDepotId,
    required List<NouvelleLigne> lignes,
    String commentaire = '',
  }) async {
    final data =
        await apiClient.post(
              '/demandes/',
              body: {
                'point_depot_id': pointDepotId,
                'lignes': lignes.map((ligne) => ligne.toJson()).toList(),
                'commentaire': commentaire,
              },
            )
            as Map<String, dynamic>;

    return Demande.fromJson(data);
  }

  Future<Demande> annuler(int id, {String motif = ''}) async {
    final data =
        await apiClient.post('/demandes/$id/annuler/', body: {'motif': motif})
            as Map<String, dynamic>;

    return Demande.fromJson(data);
  }
}
