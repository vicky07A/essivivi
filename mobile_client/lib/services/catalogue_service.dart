import '../core/api_client.dart';
import '../core/api_exception.dart';
import '../models/boisson.dart';
import '../models/paginated.dart';
import '../models/point_depot.dart';

class CatalogueService {
  CatalogueService({required this.apiClient});

  final ApiClient apiClient;

  Future<List<Boisson>> fetchBoissons({String? recherche}) {
    final query = <String, String>{};
    final terme = recherche?.trim();
    if (terme != null && terme.isNotEmpty) {
      query['search'] = terme;
    }
    return _fetchAll(
      path: '/boissons/',
      query: query,
      parseItem: Boisson.fromJson,
    );
  }

  Future<List<PointDepot>> fetchPointsDepot() {
    return _fetchAll(path: '/points-depot/', parseItem: PointDepot.fromJson);
  }

  Future<List<T>> _fetchAll<T>({
    required String path,
    required T Function(Map<String, dynamic>) parseItem,
    Map<String, String>? query,
  }) async {
    final items = <T>[];
    dynamic data = await apiClient.get(path, query: query);
    var pages = 0;

    while (true) {
      if (data is! Map<String, dynamic>) {
        throw const ApiException('Réponse inattendue du serveur.');
      }
      final page = Paginated.fromJson(data, parseItem);
      items.addAll(page.results);

      final next = page.next;
      if (next == null || next.isEmpty) {
        break;
      }
      pages += 1;
      if (pages >= 50) {
        break;
      }
      data = await apiClient.getUrl(next);
    }

    return items;
  }
}
