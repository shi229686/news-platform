from django.db import migrations

CATEGORIES = ['选集文集', '单篇著作', '传记纪实', '其他资料']


def seed(apps, schema_editor):
    BookCategory = apps.get_model('library', 'BookCategory')
    for index, name in enumerate(CATEGORIES):
        BookCategory.objects.get_or_create(name=name, defaults={'sort_order': index})


def unseed(apps, schema_editor):
    BookCategory = apps.get_model('library', 'BookCategory')
    BookCategory.objects.filter(name__in=CATEGORIES).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('library', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
