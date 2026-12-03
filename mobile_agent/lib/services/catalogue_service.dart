import '../core/api_client.dart';
import '../models/boisson.dart';
import '../models/paginated.dart';
import '../models/point_depot.dart';

class CatalogueService {
  CatalogueService({required this.apiClient});

  final ApiClient apiClient;

  Future<List<PointDepot>> fetchPointsDepot() {
    return _fetchAll('/points-depot/', PointDepot.fromJson);
  }

  Future<List<Boisson>> fetchBoissons() {
    return _fetchAll('/boissons/', Boisson.fromJson);
  }

  Future<List<T>> _fetchAll<T>(
    String path,
    T Function(Map<String, dynamic>) parseItem,
  ) async {
    final resultats = <T>[];
    String? url = path;
    var pages = 0;

    while (url != null && pages < 50) {
      final data = url.startsWith('http')
          ? await apiClient.getUrl(url)
          : await apiClient.get(url);
      final page = Paginated.fromJson(
        data as Map<String, dynamic>,
        parseItem,
      );
      resultats.addAll(page.results);
      url = page.next;
      pages += 1;
    }

    return resultats;
  }
}
