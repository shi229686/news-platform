from django.db import migrations, models


def clear_empty_emails(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    User.objects.filter(email='').update(email=None)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_email_verification_code'),
    ]

    operations = [
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(blank=True, max_length=254, null=True,
                                    verbose_name='email address'),
        ),
        migrations.RunPython(clear_empty_emails, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(blank=True, max_length=254, null=True, unique=True,
                                    verbose_name='email address'),
        ),
        migrations.AddField(
            model_name='emailverificationcode',
            name='attempts',
            field=models.PositiveSmallIntegerField(default=0, verbose_name='尝试次数'),
        ),
    ]
