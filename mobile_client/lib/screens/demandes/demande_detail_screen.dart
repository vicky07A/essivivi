import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../models/demande.dart';
import '../../services/demande_service.dart';
import '../../utils/format.dart';
import '../../widgets/statut_badge.dart';

class DemandeDetailScreen extends StatefulWidget {
  const DemandeDetailScreen({super.key, required this.demande});

  final Demande demande;

  @override
  State<DemandeDetailScreen> createState() => _DemandeDetailScreenState();
}

class _DemandeDetailScreenState extends State<DemandeDetailScreen> {
  late Demande _demande;
  bool _chargement = false;
  bool _annulation = false;

  @override
  void initState() {
    super.initState();
    _demande = widget.demande;
    _rafraichir();
  }

  Future<void> _rafraichir() async {
    setState(() => _chargement = true);
    try {
      final demande = await context.read<DemandeService>().fetchDemande(
        widget.demande.id,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _demande = demande;
        _chargement = false;
      });
    } on Object {
      if (!mounted) {
        return;
      }
      setState(() => _chargement = false);
    }
  }

  Future<void> _annuler() async {
    final motifController = TextEditingController();
    final motif = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Annuler la demande'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Cette demande sera définitivement annulée. '
              'Vous pouvez préciser un motif (optionnel).',
            ),
            const SizedBox(height: 16),
            TextField(
              controller: motifController,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Motif'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Retour'),
          ),
          FilledButton(
            onPressed: () =>
                Navigator.of(dialogContext).pop(motifController.text.trim()),
            child: const Text('Annuler la demande'),
          ),
        ],
      ),
    );
    motifController.dispose();

    if (motif == null || !mounted) {
      return;
    }

    setState(() => _annulation = true);
    try {
      final demande = await context.read<DemandeService>().annuler(
        _demande.id,
        motif: motif,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _demande = demande;
        _annulation = false;
      });
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Demande annulée.')));
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() => _annulation = false);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(_demande.reference)),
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
                          'Demande ${_demande.reference}',
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      StatutBadge(statut: _demande.statut),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Soumise le ${formatDateHeure(_demande.dateSoumission)}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                  if (_demande.affectationActive != null) ...[
                    const SizedBox(height: 12),
                    _InfoRow(
                      icon: Icons.delivery_dining_outlined,
                      label: 'Agent affecté',
                      value:
                          'Matricule ${_demande.affectationActive!.matricule}',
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
                    'Point de dépôt',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 12),
                  _InfoRow(
                    icon: Icons.storefront_outlined,
                    label: _demande.pointDepot.nom,
                    value:
                        '${_demande.pointDepot.typeLabel} · ${_demande.pointDepot.adresse}',
                  ),
                  if (_demande.commentaire.trim().isNotEmpty) ...[
                    const SizedBox(height: 12),
                    _InfoRow(
                      icon: Icons.chat_bubble_outline_rounded,
                      label: 'Commentaire',
                      value: _demande.commentaire,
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
                    'Boissons demandées',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 8),
                  for (var index = 0; index < _demande.lignes.length; index++)
                    _LigneTile(
                      ligne: _demande.lignes[index],
                      dernier: index == _demande.lignes.length - 1,
                    ),
                  const Divider(height: 24),
                  Row(
                    children: [
                      Text(
                        'Total',
                        style: theme.textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        formatFcfa(_demande.total),
                        style: theme.textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                          color: theme.colorScheme.primary,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          if (_demande.estAnnulable) ...[
            const SizedBox(height: 20),
            OutlinedButton.icon(
              onPressed: _annulation ? null : _annuler,
              icon: _annulation
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.cancel_outlined),
              label: const Text('Annuler la demande'),
              style: OutlinedButton.styleFrom(
                foregroundColor: theme.colorScheme.error,
                side: BorderSide(color: theme.colorScheme.error),
                minimumSize: const Size.fromHeight(48),
              ),
            ),
          ],
          const SizedBox(height: 24),
        ],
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

  final LigneDemande ligne;
  final bool dernier;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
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
              const SizedBox(width: 12),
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
