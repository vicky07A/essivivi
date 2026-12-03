class User {
  const User({
    required this.id,
    required this.username,
    required this.firstName,
    required this.lastName,
    required this.email,
    required this.role,
    required this.isActive,
  });

  final int id;
  final String username;
  final String firstName;
  final String lastName;
  final String email;
  final String role;
  final bool isActive;

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: (json['id'] as num).toInt(),
      username: json['username'] as String? ?? '',
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      email: json['email'] as String? ?? '',
      role: json['role'] as String? ?? '',
      isActive: json['is_active'] as bool? ?? true,
    );
  }

  String get displayName {
    final fullName = [
      firstName,
      lastName,
    ].where((part) => part.trim().isNotEmpty).join(' ').trim();
    return fullName.isEmpty ? username : fullName;
  }

  String get initials {
    final source = displayName.trim();
    if (source.isEmpty) {
      return '?';
    }
    final words = source.split(RegExp(r'\s+'));
    if (words.length == 1) {
      return words.first.substring(0, 1).toUpperCase();
    }
    return '${words.first.substring(0, 1)}${words.last.substring(0, 1)}'
        .toUpperCase();
  }

  String get roleLabel {
    switch (role) {
      case 'CLIENT':
        return 'Client';
      case 'AGENT':
        return 'Agent';
      case 'RESPONSABLE':
        return 'Responsable';
      default:
        return role;
    }
  }
}
