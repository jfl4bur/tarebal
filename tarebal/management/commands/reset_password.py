from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Resetea la contraseña de un usuario por email. Opcionalmente lo convierte en superusuario.'

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True, help='Email del usuario')
        parser.add_argument('--password', required=True, help='Nueva contraseña')
        parser.add_argument('--superuser', action='store_true', help='Convertir en superusuario')

    def handle(self, *args, **options):
        email = options['email']
        password = options['password']
        make_super = options['superuser']

        User = get_user_model()
        user = User.objects.filter(email=email).first()
        if not user:
            raise CommandError(f'No existe usuario con email {email}')

        user.set_password(password)
        user.is_staff = True
        if make_super:
            user.is_superuser = True
        user.save()
        self.stdout.write(self.style.SUCCESS(f'Contraseña reseteada para {email}'))


