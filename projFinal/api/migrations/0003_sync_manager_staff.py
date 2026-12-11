from django.db import migrations


def synchronize_manager_access(apps, schema_editor):
    User = apps.get_model("api", "User")
    User.objects.filter(role="gerente").update(is_staff=True)
    User.objects.filter(is_superuser=False).exclude(role="gerente").update(
        is_staff=False
    )


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0002_alter_consulta_duracao_minutos_and_more"),
    ]

    operations = [
        migrations.RunPython(
            synchronize_manager_access,
            migrations.RunPython.noop,
        ),
    ]
