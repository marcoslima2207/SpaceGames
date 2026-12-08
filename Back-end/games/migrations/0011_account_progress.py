from itertools import islice

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def credit_existing_activity(apps, schema_editor):
    database = schema_editor.connection.alias
    awards = apps.get_model('games', 'ExperienceAward').objects.using(database)
    for model, action, points in (
        ('Favorito', 'favorite', 25),
        ('Biblioteca', 'library', 150),
        ('Avaliacao', 'review', 75),
    ):
        activity = apps.get_model('games', model).objects.using(database)
        entries = activity.order_by().values_list('usuario_id', 'jogo_id').iterator()
        while batch := list(islice(entries, 500)):
            awards.bulk_create([
                awards.model(user_id=user_id, action=action, reference=str(game_id), points=points)
                for user_id, game_id in batch
            ])


class Migration(migrations.Migration):
    dependencies = [
        ('games', '0010_accountavatar'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='accountavatar',
            name='pilot',
            field=models.SlugField(max_length=32, blank=True),
        ),
        migrations.CreateModel(
            name='ExperienceAward',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(max_length=12)),
                ('reference', models.CharField(max_length=32)),
                ('points', models.PositiveSmallIntegerField()),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'constraints': [
                    models.UniqueConstraint(fields=('user', 'action', 'reference'), name='unique_experience_award'),
                ],
            },
        ),
        migrations.RunPython(credit_existing_activity, migrations.RunPython.noop),
    ]
