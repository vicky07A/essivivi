import 'package:flutter/material.dart';

import '../models/demande.dart';

class StatutBadge extends StatelessWidget {
  const StatutBadge({super.key, required this.statut});

  final String statut;

  Color _color(BuildContext context) {
    switch (statut) {
      case DemandeStatut.soumise:
        return const Color(0xFF1565C0);
      case DemandeStatut.affectee:
        return const Color(0xFF6A1B9A);
      case DemandeStatut.enLivraison:
        return const Color(0xFFEF6C00);
      case DemandeStatut.partielle:
        return const Color(0xFF00838F);
      case DemandeStatut.livree:
        return const Color(0xFF2E7D32);
      case DemandeStatut.clotureePartielle:
        return const Color(0xFF4E342E);
      case DemandeStatut.annulee:
        return Theme.of(context).colorScheme.error;
      default:
        return Theme.of(context).colorScheme.outline;
    }
  }

  @override
  Widget build(BuildContext context) {
    final color = _color(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        DemandeStatut.label(statut),
        style: TextStyle(
          color: color,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}
