import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../models/depot.dart';
import '../../models/paiement.dart';
import '../../services/depot_service.dart';
import '../../utils/format.dart';
import '../missions/paiement_screen.dart';

class DepotDetailScreen extends StatefulWidget {
  const DepotDetailScreen({super.key, required this.depot});

  final Depot depot;

  @override
  State<DepotDetailScreen> createState() => _DepotDetailScreenState();
}

class _DepotDetailScreenState extends State<DepotDetailScreen> {
  late Depot _depot;
  bool _chargement = false;

  @override
  void initState() {
    super.initState();
    _depot = widget.depot;
    _rafraichir();
  }

  Future<void> _rafraichir() async {
    setState(() => _chargement = true);
    try {
      final depot = await context.read<DepotService>().fetchDepot(_depot.id);
      if (!mounted) {
        return;
      }
      setState(() {
        _depot = depot;
        _chargement = false;
      });
    } on Object {
      if (!mounted) {
        return;
      }
      setState(() => _chargement = false);
    }
  }

  Future<void> _encaisser() async {
    final paye = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(
        builder: (_) => PaiementScreen(depot: _depot),
      ),
    );
    if (!mounted || paye != true) {
      return;
    }
    await _rafraichir();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final depot = _depot;

    return Scaffold(
      appBar: AppBar(title: Text('Dépôt #${depot.id}')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (_chargement) const LinearProgressIndicator(),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          depot.pointDepot.nom,
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      _PaiementBadge(depot: depot),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    depot.pointDepot.adresse,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                  const SizedBox(height: 12),
                  _InfoRow(
                    icon: Icons.schedule_rounded,
                    label: 'Date du dépôt',
                    value: formatDateHeure(depot.dateDepot),
                  ),
                  const SizedBox(height: 8),
                  _InfoRow(
                    icon: Icons.badge_outlined,
                    label: 'Matricule agent',
                    value: depot.agentMatricule,
                  ),
                  if (depot.demandeReference != null) ...[
                    const SizedBox(height: 8),
                    _InfoRow(
                      icon: Icons.receipt_long_outlined,
                      label: 'Demande',
                      value: depot.demandeReference!,
                    ),
                  ],
                  if (depot.estLie) ...[
                    const SizedBox(height: 8),
                    _InfoRow(
                      icon: Icons.link_rounded,
                      label: 'Affectation',
                      value: '#${depot.affectation}',
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Marchandises déposées',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 8),
                  for (var index = 0; index < depot.lignes.length; index++)
                    _LigneTile(
                      ligne: depot.lignes[index],
                      dernier: index == depot.lignes.length - 1,
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  _MontantRow(label: 'Montant du dépôt', value: depot.montant),
                  const SizedBox(height: 8),
                  _MontantRow(label: 'Encaissé', value: depot.montantPaye),
                  const Divider(height: 24),
                  _MontantRow(
                    label: 'Reste à payer',
                    value: depot.resteAPayer,
                    accent: true,
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Encaissements',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 8),
                  if (depot.paiements.isEmpty)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      child: Text(
                        'Aucun paiement enregistré.',
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    )
                  else
                    for (var index = 0;
                        index < depot.paiements.length;
                        index++)
                      _PaiementTile(
                        paiement: depot.paiements[index],
                        dernier: index == depot.paiements.length - 1,
                      ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),
          if (!depot.estSolde)
            FilledButton.icon(
              onPressed: _encaisser,
              icon: const Icon(Icons.payments_outlined),
              label: const Text('Encaisser un paiement'),
            ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

class _PaiementBadge extends StatelessWidget {
  const _PaiementBadge({required this.depot});

  final Depot depot;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final solde = depot.estSolde;
    final color = solde ? const Color(0xFF2E7D32) : const Color(0xFFEF6C00);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        solde ? 'Soldé' : 'Reste ${formatFcfa(depot.resteAPayer)}',
        style: theme.textTheme.bodySmall?.copyWith(
          color: color,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: theme.colorScheme.onSurfaceVariant),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
              Text(value, style: theme.textTheme.bodyMedium),
            ],
          ),
        ),
      ],
    );
  }
}

class _LigneTile extends StatelessWidget {
  const _LigneTile({required this.ligne, required this.dernier});

  final LigneDepot ligne;
  final bool dernier;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      ligne.boisson.nom,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      '${ligne.quantite} × ${formatFcfa(ligne.prixUnitaire)}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              Text(
                formatFcfa(ligne.montant),
                style: theme.textTheme.bodyMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
        if (!dernier) const Divider(height: 1),
      ],
    );
  }
}

class _MontantRow extends StatelessWidget {
  const _MontantRow({
    required this.label,
    required this.value,
    this.accent = false,
  });

  final String label;
  final int value;
  final bool accent;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      children: [
        Text(
          label,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
        const Spacer(),
        Text(
          formatFcfa(value),
          style: theme.textTheme.titleSmall?.copyWith(
            fontWeight: FontWeight.w700,
            color: accent ? theme.colorScheme.primary : null,
          ),
        ),
      ],
    );
  }
}

class _PaiementTile extends StatelessWidget {
  const _PaiementTile({required this.paiement, required this.dernier});

  final Paiement paiement;
  final bool dernier;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            children: [
              Icon(
                Icons.payments_outlined,
                size: 20,
                color: theme.colorScheme.onSurfaceVariant,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      paiement.modeLabel,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      '${formatDateHeure(paiement.dateEncaissement)}'
                      '${paiement.reference.isEmpty ? '' : ' · ${paiement.reference}'}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              Text(
                formatFcfa(paiement.montant),
                style: theme.textTheme.bodyMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ),
        if (!dernier) const Divider(height: 1),
      ],
    );
  }
}
