import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../core/idempotence.dart';
import '../../models/demande.dart';
import '../../services/depot_service.dart';
import '../../utils/format.dart';
import 'paiement_screen.dart';

class DepotFormScreen extends StatefulWidget {
  const DepotFormScreen({super.key, required this.demande});

  final Demande demande;

  @override
  State<DepotFormScreen> createState() => _DepotFormScreenState();
}

class _DepotFormScreenState extends State<DepotFormScreen> {
  late final List<_LigneSaisie> _lignes;
  late String _cleIdempotence;
  bool _envoi = false;

  @override
  void initState() {
    super.initState();
    _lignes = widget.demande.lignes
        .where((ligne) => ligne.quantiteRestante > 0)
        .map((ligne) => _LigneSaisie(ligne))
        .toList();
    _cleIdempotence = nouvelleCleIdempotence();
    for (final ligne in _lignes) {
      ligne.controller.addListener(_surSaisie);
    }
  }

  @override
  void dispose() {
    for (final ligne in _lignes) {
      ligne.controller
        ..removeListener(_surSaisie)
        ..dispose();
    }
    super.dispose();
  }

  void _surSaisie() {
    _cleIdempotence = nouvelleCleIdempotence();
    setState(() {});
  }

  int get _total {
    return _lignes.fold(0, (sum, ligne) {
      final quantite = int.tryParse(ligne.controller.text.trim()) ?? 0;
      return sum + quantite * ligne.demande.prixUnitaire;
    });
  }

  int get _quantiteSaisie {
    return _lignes.fold(
      0,
      (sum, ligne) =>
          sum + (int.tryParse(ligne.controller.text.trim()) ?? 0),
    );
  }

  Future<void> _enregistrer() async {
    if (_quantiteSaisie <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Saisissez au moins une quantité.')),
      );
      return;
    }

    final nouvellesLignes = <NouvelleLigneDepot>[];
    for (final ligne in _lignes) {
      final quantite = int.tryParse(ligne.controller.text.trim()) ?? 0;
      if (quantite == 0) {
        continue;
      }
      if (quantite < 0 || quantite > ligne.demande.quantiteRestante) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Quantité invalide pour ${ligne.demande.boisson.nom} '
              '(maximum ${ligne.demande.quantiteRestante}).',
            ),
          ),
        );
        return;
      }
      nouvellesLignes.add(
        NouvelleLigneDepot(
          ligneDemandeId: ligne.demande.id,
          quantite: quantite,
        ),
      );
    }

    final affectation = widget.demande.affectationActive;
    if (affectation == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Aucune affectation active.')),
      );
      return;
    }

    FocusScope.of(context).unfocus();
    setState(() => _envoi = true);
    try {
      final depot = await context
          .read<DepotService>()
          .enregistrerDepotLie(
            affectationId: affectation.id,
            lignes: nouvellesLignes,
            cleIdempotence: _cleIdempotence,
          );
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      final encaisser = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Dépôt enregistré'),
          content: Text(
            'Dépôt #${depot.id} enregistré pour ${formatFcfa(depot.montant)}. '
            'Souhaitez-vous encaisser un paiement maintenant ?',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(false),
              child: const Text('Plus tard'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(true),
              child: const Text('Encaisser'),
            ),
          ],
        ),
      );
      if (!mounted) {
        return;
      }
      if (encaisser == true) {
        await Navigator.of(context).push<bool>(
          MaterialPageRoute<bool>(
            builder: (_) => PaiementScreen(depot: depot, peutPlusTard: false),
          ),
        );
      }
      if (!mounted) {
        return;
      }
      Navigator.of(context).pop(depot);
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final demande = widget.demande;

    return Scaffold(
      appBar: AppBar(title: const Text('Enregistrer un dépôt')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    demande.reference,
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${demande.pointDepot.nom} · ${demande.pointDepot.adresse}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          if (_lignes.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Icon(
                      Icons.check_circle_outline_rounded,
                      size: 48,
                      color: theme.colorScheme.primary,
                    ),
                    const SizedBox(height: 12),
                    const Text('Toutes les lignes sont déjà livrées.'),
                  ],
                ),
              ),
            )
          else
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Quantités livrées',
                      style: theme.textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Indiquez les quantités déposées pour chaque boisson.',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                    const SizedBox(height: 12),
                    for (final ligne in _lignes) ...[
                      _LigneSaisieTile(
                        saisie: ligne,
                        onChanged: _surSaisie,
                      ),
                      if (ligne != _lignes.last) const Divider(height: 1),
                    ],
                  ],
                ),
              ),
            ),
          const SizedBox(height: 12),
          if (_lignes.isNotEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Text(
                      'Montant du dépôt',
                      style: theme.textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      formatFcfa(_total),
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w800,
                        color: theme.colorScheme.primary,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 20),
          if (_lignes.isNotEmpty)
            FilledButton.icon(
              onPressed: _envoi ? null : _enregistrer,
              icon: _envoi
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.check_rounded),
              label: const Text('Enregistrer le dépôt'),
            ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

class _LigneSaisie {
  _LigneSaisie(this.demande) : controller = TextEditingController(text: '0');

  final LigneDemande demande;
  final TextEditingController controller;
}

class _LigneSaisieTile extends StatelessWidget {
  const _LigneSaisieTile({required this.saisie, required this.onChanged});

  final _LigneSaisie saisie;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final ligne = saisie.demande;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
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
                const SizedBox(height: 2),
                Text(
                  'Reste ${ligne.quantiteRestante} · ${formatFcfa(ligne.prixUnitaire)}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          SizedBox(
            width: 88,
            child: TextField(
              controller: saisie.controller,
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly],
              decoration: const InputDecoration(
                isDense: true,
                labelText: 'Qté',
              ),
              onChanged: (_) => onChanged(),
            ),
          ),
        ],
      ),
    );
  }
}
