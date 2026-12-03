class Boisson {
  const Boisson({
    required this.id,
    required this.code,
    required this.nom,
    required this.type,
    required this.uniteVente,
    required this.prixUnitaire,
    required this.actif,
  });

  final int id;
  final String code;
  final String nom;
  final String type;
  final String uniteVente;
  final int prixUnitaire;
  final bool actif;

  factory Boisson.fromJson(Map<String, dynamic> json) {
    return Boisson(
      id: (json['id'] as num).toInt(),
      code: json['code'] as String? ?? '',
      nom: json['nom'] as String? ?? '',
      type: json['type'] as String? ?? '',
      uniteVente: json['unite_vente'] as String? ?? '',
      prixUnitaire: (json['prix_unitaire'] as num?)?.toInt() ?? 0,
      actif: json['actif'] as bool? ?? true,
    );
  }
}
