import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

from apps.accounts.models import User

if not User.objects.filter(email='admin@admin.com').exists():
    User.objects.create_superuser(
        email='admin@admin.com',
        password='admin',
        full_name='Super Admin'
    )
    print("SUCCESS: Admin user created!")
else:
    u = User.objects.get(email='admin@admin.com')
    u.set_password('admin')
    u.save()
    print("SUCCESS: Admin password reset to 'admin'!")
