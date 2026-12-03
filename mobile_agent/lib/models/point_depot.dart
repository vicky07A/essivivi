class PointDepot {
  const PointDepot({
    required this.id,
    required this.clientId,
    required this.nom,
    required this.type,
    required this.adresse,
    required this.latitude,
    required this.longitude,
    required this.actif,
  });

  final int id;
  final int clientId;
  final String nom;
  final String type;
  final String adresse;
  final double? latitude;
  final double? longitude;
  final bool actif;

  factory PointDepot.fromJson(Map<String, dynamic> json) {
    return PointDepot(
      id: (json['id'] as num).toInt(),
      clientId: (json['client'] as num?)?.toInt() ?? 0,
      nom: json['nom'] as String? ?? '',
      type: json['type'] as String? ?? '',
      adresse: json['adresse'] as String? ?? '',
      latitude: double.tryParse('${json['latitude']}'),
      longitude: double.tryParse('${json['longitude']}'),
      actif: json['actif'] as bool? ?? true,
    );
  }

  bool get aCoordonnees => latitude != null && longitude != null;

  String get typeLabel {
    switch (type) {
      case 'BAR':
        return 'Bar';
      case 'RESTAURANT':
        return 'Restaurant';
      case 'CAFETERIA':
        return 'Cafétéria';
      case 'AUTRE':
        return 'Autre';
      default:
        return type;
    }
  }
}
