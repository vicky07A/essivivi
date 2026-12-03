class PaiementMode {
  static const especes = 'ESPECES';
  static const mobileMoney = 'MOBILE_MONEY';
  static const virement = 'VIREMENT';
  static const cheque = 'CHEQUE';
  static const autre = 'AUTRE';

  static const valeurs = [especes, mobileMoney, virement, cheque, autre];

  static String label(String mode) {
    switch (mode) {
      case especes:
        return 'Espèces';
      case mobileMoney:
        return 'Mobile Money';
      case virement:
        return 'Virement';
      case cheque:
        return 'Chèque';
      case autre:
        return 'Autre';
      default:
        return mode;
    }
  }
}

class Paiement {
  const Paiement({
    required this.id,
    required this.depotId,
    required this.agentId,
    required this.agentMatricule,
    required this.montant,
    required this.mode,
    required this.modeLabel,
    required this.reference,
    required this.dateEncaissement,
    required this.dateSaisie,
  });

  final int id;
  final int depotId;
  final int agentId;
  final String agentMatricule;
  final int montant;
  final String mode;
  final String modeLabel;
  final String reference;
  final DateTime dateEncaissement;
  final DateTime dateSaisie;

  factory Paiement.fromJson(Map<String, dynamic> json) {
    return Paiement(
      id: (json['id'] as num).toInt(),
      depotId: (json['depot'] as num).toInt(),
      agentId: (json['agent_id'] as num?)?.toInt() ?? 0,
      agentMatricule: json['agent_matricule'] as String? ?? '',
      montant: (json['montant'] as num?)?.toInt() ?? 0,
      mode: json['mode'] as String? ?? PaiementMode.especes,
      modeLabel:
          json['mode_label'] as String? ??
          PaiementMode.label(json['mode'] as String? ?? ''),
      reference: json['reference'] as String? ?? '',
      dateEncaissement: DateTime.parse(json['date_encaissement'] as String),
      dateSaisie: DateTime.parse(json['date_saisie'] as String),
    );
  }
}
