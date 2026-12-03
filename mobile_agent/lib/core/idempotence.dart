import 'dart:math';

String nouvelleCleIdempotence() {
  final random = Random.secure();
  final octets = List.generate(16, (_) => random.nextInt(256));
  final suffixe = octets
      .map((octet) => octet.toRadixString(16).padLeft(2, '0'))
      .join();
  return '${DateTime.now().microsecondsSinceEpoch.toRadixString(16)}$suffixe';
}
