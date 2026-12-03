import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/api_exception.dart';
import '../../models/demande.dart';
import '../../models/depot.dart';
import '../../services/demande_service.dart';
import '../../utils/format.dart';
import '../../widgets/statut_badge.dart';
import 'depot_form_screen.dart';

class MissionDetailScreen extends StatefulWidget {
  const MissionDetailScreen({super.key, required this.demande});

  final Demande demande;

  @override
  State<MissionDetailScreen> createState() => _MissionDetailScreenState();
}

class _MissionDetailScreenState extends State<MissionDetailScreen> {
  late Demande _demande;
  bool _chargement = false;
  bool _demarrage = false;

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

  Future<void> _demarrer() async {
    setState(() => _demarrage = true);
    try {
      final demande = await context.read<DemandeService>().demarrer(_demande.id);
      if (!mounted) {
        return;
      }
      setState(() {
        _demande = demande;
        _demarrage = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Livraison démarrée.')),
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() => _demarrage = false);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _ouvrirCarte() async {
    final point = _demande.pointDepot;
    if (!point.aCoordonnees) {
      return;
    }
    final uri = Uri.parse(
      'https://www.google.com/maps/search/?api=1&query=${point.latitude},${point.longitude}',
    );
    final ouvert = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!ouvert && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Impossible d’ouvrir la carte.')),
      );
    }
  }

  Future<void> _enregistrerDepot() async {
    final affectation = _demande.affectationActive;
    if (affectation == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Aucune affectation active.')),
      );
      return;
    }

    final depot = await Navigator.of(context).push<Depot>(
      MaterialPageRoute<Depot>(
        builder: (_) => DepotFormScreen(demande: _demande),
      ),
    );
    if (!mounted || depot == null) {
      return;
    }
    await _rafraichir();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final point = _demande.pointDepot;
    final affectation = _demande.affectationActive;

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
                          'Mission ${_demande.reference}',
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
                  if (affectation != null) ...[
                    const SizedBox(height: 12),
                    _InfoRow(
                      icon: Icons.badge_outlined,
                      label: 'Matricule agent',
                      value: affectation.matricule,
                    ),
                    if (affectation.dateDebut != null) ...[
                      const SizedBox(height: 8),
                      _InfoRow(
                        icon: Icons.assignment_ind_outlined,
                        label: 'Affectation',
                        value:
                            'Depuis le ${formatDateHeure(affectation.dateDebut!)}',
                      ),
                    ],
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
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          'Point de dépôt',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      if (point.aCoordonnees)
                        TextButton.icon(
                          onPressed: _ouvrirCarte,
                          icon: const Icon(Icons.map_outlined, size: 18),
                          label: const Text('Carte'),
                        ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  _InfoRow(
                    icon: Icons.storefront_outlined,
                    label: point.nom,
                    value: '${point.typeLabel} · ${point.adresse}',
                  ),
                  if (point.aCoordonnees) ...[
                    const SizedBox(height: 8),
                    _InfoRow(
                      icon: Icons.my_location_rounded,
                      label: 'Coordonnées',
                      value:
                          '${point.latitude!.toStringAsFixed(5)}, ${point.longitude!.toStringAsFixed(5)}',
                    ),
                  ],
                  if (_demande.commentaire.trim().isNotEmpty) ...[
                    const SizedBox(height: 12),
                    _InfoRow(
                      icon: Icons.chat_bubble_outline_rounded,
                      label: 'Commentaire du client',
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
                  Row(
                    children: [
                      Text(
                        'Boissons à livrer',
                        style: theme.textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        '${_demande.quantiteLivree} / ${_demande.quantiteTotale}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: LinearProgressIndicator(
                      value: _demande.progression,
                      minHeight: 7,
                      backgroundColor:
                          theme.colorScheme.surfaceContainerHighest,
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
                        'Total demande',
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
          const SizedBox(height: 20),
          if (_demande.peutDemarrer)
            FilledButton.icon(
              onPressed: _demarrage ? null : _demarrer,
              icon: _demarrage
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.play_arrow_rounded),
              label: const Text('Démarrer la livraison'),
            ),
          if (_demande.peutLivrer)
            FilledButton.icon(
              onPressed: _enregistrerDepot,
              icon: const Icon(Icons.inventory_2_outlined),
              label: const Text('Enregistrer un dépôt'),
            ),
          if (_demande.estTerminee) ...[
            const SizedBox(height: 4),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  Icons.check_circle_outline_rounded,
                  size: 18,
                  color: theme.colorScheme.onSurfaceVariant,
                ),
                const SizedBox(width: 6),
                Text(
                  'Mission terminée',
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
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
          padding: const EdgeInsets.symmetric(vertical: 10),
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
                    const SizedBox(height: 2),
                    Text(
                      'Demandé : ${ligne.quantite} · Livré : ${ligne.quantiteLivree}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    'Reste ${ligne.quantiteRestante}',
                    style: theme.textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: ligne.estComplete
                          ? const Color(0xFF2E7D32)
                          : theme.colorScheme.primary,
                    ),
                  ),
                  Text(
                    formatFcfa(ligne.prixUnitaire),
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
        if (!dernier) const Divider(height: 1),
      ],
    );
  }
}
