import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tarebal.settings_local')
django.setup()

from django.contrib.auth import get_user_model


def reset_password(email: str, password: str) -> bool:
    User = get_user_model()
    user = User.objects.filter(email=email).first()
    if not user:
        return False
    user.set_password(password)
    if not user.is_staff:
        user.is_staff = True
    if not user.is_superuser and email == 'admin@example.com':
        user.is_superuser = True
    user.save()
    return True


if __name__ == '__main__':
    changed_admin = reset_password('admin@example.com', 'admin123')
    changed_user = reset_password('jflabur@gmail.com', 'tarebal123')
    print({'admin@example.com': changed_admin, 'jflabur@gmail.com': changed_user})


