import 'package:intl/intl.dart';

final NumberFormat _montantFormat = NumberFormat.decimalPattern('fr_FR');
final DateFormat _dateHeureFormat = DateFormat('dd/MM/yyyy à HH:mm');
final DateFormat _dateFormat = DateFormat('dd/MM/yyyy');

String formatFcfa(num value) {
  return '${_montantFormat.format(value)} FCFA';
}

String formatDateHeure(DateTime value) {
  return _dateHeureFormat.format(value.toLocal());
}

String formatDate(DateTime value) {
  return _dateFormat.format(value.toLocal());
}
