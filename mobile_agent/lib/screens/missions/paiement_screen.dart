import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../core/idempotence.dart';
import '../../models/depot.dart';
import '../../models/paiement.dart';
import '../../services/depot_service.dart';
import '../../utils/format.dart';

class PaiementScreen extends StatefulWidget {
  const PaiementScreen({
    super.key,
    required this.depot,
    this.peutPlusTard = true,
  });

  final Depot depot;
  final bool peutPlusTard;

  @override
  State<PaiementScreen> createState() => _PaiementScreenState();
}

class _PaiementScreenState extends State<PaiementScreen> {
  late final TextEditingController _montantController;
  final _referenceController = TextEditingController();
  late String _mode;
  late String _cleIdempotence;
  bool _envoi = false;

  @override
  void initState() {
    super.initState();
    _montantController = TextEditingController(
      text: widget.depot.resteAPayer > 0 ? '${widget.depot.resteAPayer}' : '',
    );
    _mode = PaiementMode.especes;
    _cleIdempotence = nouvelleCleIdempotence();
    _montantController.addListener(_surSaisie);
    _referenceController.addListener(_surSaisie);
  }

  @override
  void dispose() {
    _montantController
      ..removeListener(_surSaisie)
      ..dispose();
    _referenceController
      ..removeListener(_surSaisie)
      ..dispose();
    super.dispose();
  }

  void _surSaisie() {
    _cleIdempotence = nouvelleCleIdempotence();
    setState(() {});
  }

  Future<void> _encaisser() async {
    final montant = int.tryParse(_montantController.text.trim()) ?? 0;
    if (montant <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Saisissez un montant valide.')),
      );
      return;
    }
    if (montant > widget.depot.resteAPayer) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Le montant dépasse le reste à payer '
            '(${formatFcfa(widget.depot.resteAPayer)}).',
          ),
        ),
      );
      return;
    }

    FocusScope.of(context).unfocus();
    setState(() => _envoi = true);
    try {
      final paiement = await context.read<DepotService>().encaisser(
        depotId: widget.depot.id,
        montant: montant,
        mode: _mode,
        reference: _referenceController.text.trim(),
        cleIdempotence: _cleIdempotence,
      );
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      await showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Paiement enregistré'),
          content: Text(
            '${formatFcfa(paiement.montant)} encaissés '
            '(${paiement.modeLabel}).',
          ),
          actions: [
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Fermer'),
            ),
          ],
        ),
      );
      if (!mounted) {
        return;
      }
      Navigator.of(context).pop(true);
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
    final depot = widget.depot;
    final dejaSolde = depot.resteAPayer == 0;

    return Scaffold(
      appBar: AppBar(title: const Text('Encaisser un paiement')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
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
                          'Dépôt #${depot.id}',
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      Text(
                        depot.pointDepot.nom,
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                  if (depot.demandeReference != null) ...[
                    const SizedBox(height: 4),
                    Text(
                      'Demande ${depot.demandeReference}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                  const Divider(height: 24),
                  _MontantRow(label: 'Montant du dépôt', value: depot.montant),
                  const SizedBox(height: 6),
                  _MontantRow(
                    label: 'Déjà payé',
                    value: depot.montantPaye,
                  ),
                  const SizedBox(height: 6),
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
          if (dejaSolde)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Icon(
                      Icons.verified_rounded,
                      size: 48,
                      color: theme.colorScheme.primary,
                    ),
                    const SizedBox(height: 12),
                    const Text('Ce dépôt est entièrement soldé.'),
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
                      'Nouveau paiement',
                      style: theme.textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _montantController,
                      keyboardType: TextInputType.number,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: const InputDecoration(
                        labelText: 'Montant (FCFA)',
                        prefixIcon: Icon(Icons.payments_outlined),
                      ),
                    ),
                    const SizedBox(height: 16),
                    DropdownButtonFormField<String>(
                      initialValue: _mode,
                      decoration: const InputDecoration(
                        labelText: 'Mode de paiement',
                        prefixIcon: Icon(Icons.account_balance_wallet_outlined),
                      ),
                      items: [
                        for (final mode in PaiementMode.valeurs)
                          DropdownMenuItem(
                            value: mode,
                            child: Text(PaiementMode.label(mode)),
                          ),
                      ],
                      onChanged: (value) {
                        if (value == null) {
                          return;
                        }
                        setState(() {
                          _mode = value;
                          _cleIdempotence = nouvelleCleIdempotence();
                        });
                      },
                    ),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _referenceController,
                      textInputAction: TextInputAction.done,
                      decoration: const InputDecoration(
                        labelText: 'Référence (optionnel)',
                        prefixIcon: Icon(Icons.tag_rounded),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 20),
          if (!dejaSolde)
            FilledButton.icon(
              onPressed: _envoi ? null : _encaisser,
              icon: _envoi
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.payments_rounded),
              label: const Text('Enregistrer le paiement'),
            ),
          if (dejaSolde || widget.peutPlusTard) ...[
            const SizedBox(height: 8),
            TextButton(
              onPressed: _envoi
                  ? null
                  : () => Navigator.of(context).pop(dejaSolde),
              child: Text(dejaSolde ? 'Fermer' : 'Plus tard'),
            ),
          ],
          const SizedBox(height: 24),
        ],
      ),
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
