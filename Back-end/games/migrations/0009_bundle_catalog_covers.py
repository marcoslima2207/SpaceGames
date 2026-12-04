from django.db import migrations
from django.db.models import Q


COVERS = [
    {
        "pk": 1,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT-xEkqwgciMgLdUYTR7PhC_LSuQ2A1SANB3rco3BEfcA&s=10",
        "file": "jogos/images_halo1.jfif"
    },
    {
        "pk": 4,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRM2cwrBN_ZAllrIGtDMgEKX6JOi4NP0D-4BFU05FnXcQ&s=10",
        "file": "jogos/balatro.jpg"
    },
    {
        "pk": 8,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTilIjlt3JH8UJQ0DXtXMcG2_5aoAHaUOJ2wbUffMY9_w&s=10",
        "file": "jogos/undertale.png"
    },
    {
        "pk": 11,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSY7w9AiJRe0s2Ezv6K_0AZC8q0sK3E8WZ6-vwyd-MfcA&s=10",
        "file": "jogos/pes-2013.jpg"
    },
    {
        "pk": 12,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSa3JaKbEjDDdaeDmNhsgI71OZr059r691qVZ9CDf35fw&s=10",
        "file": "jogos/final-fantasy-v.jpg"
    },
    {
        "pk": 13,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRw7mGIqzsJxdnP9fw0ShSfZC6loGwLa6DvYPRFl3FQ4w&s=10",
        "file": "jogos/dark-souls.jpg"
    },
    {
        "pk": 14,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTTmcZ8k_2CZQxYtRbx8k5Eh_S3Z_TSw1b1p2ymad5EHw&s=10",
        "file": "jogos/dead-cells.jpg"
    },
    {
        "pk": 15,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTEBjJ-HtM1aWt58ZIC83Vzf6_2XRLv13ToT8dCyKJ1ng&s=10",
        "file": "jogos/brotato.jpg"
    },
    {
        "pk": 16,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSqEplg56LA_8cKZ8JFxgzpNYPVRcOPG0u7N7aMr5LHlQ&s=10",
        "file": "jogos/not-a-human.jpg"
    },
    {
        "pk": 17,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT7Y1RSn0KE1_XzXcWfNExCACZa9039BEX8EyfBgGqCHg&s=10",
        "file": "jogos/resident-evil-2.jpg"
    },
    {
        "pk": 18,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS7eTKS19tll4L97yd5-K8icPMOqVjKwmNcGZ4RGMidew&s=10",
        "file": "jogos/super-meat-boy.jpg"
    },
    {
        "pk": 20,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRqryqo8h8hplYq16vH5xmbz-P2kpPfL9cPL5HC2F2l4A&s=10",
        "file": "jogos/the-sims.jpg"
    },
    {
        "pk": 21,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRaU_ZcCdTgZ519I3iveLgEymVYILa-KdlZah_f-gWoCw&s=10",
        "file": "jogos/forager.jpg"
    },
    {
        "pk": 22,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRilPfspcBoC3kfjIWj8ojLvZ9iIV_qhkFyD8W5-EmzCQ&s=10",
        "file": "jogos/crazy-taxi.jpg"
    },
    {
        "pk": 23,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQ5g29KNJ7tCTYUh9PkRJmeK80UVxV44lT2qYD9Clpeiw&s=10",
        "file": "jogos/manhunt-2.jpg"
    },
    {
        "pk": 24,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR780ghrRjZhyHtJ4oPB4clTr-Q3WSdpDm4f96awTK3Kw&s=10",
        "file": "jogos/outlast.jpg"
    },
    {
        "pk": 25,
        "url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRZQYy2jciLkzRMqzzgLrsMvUl1lTz_-xIOaFU1JNoCGg&s=10",
        "file": "jogos/rayman-legends.jpg"
    }
]


def use_bundled_covers(apps, schema_editor):
    Game = apps.get_model('games', 'Jogo')
    games = Game.objects.using(schema_editor.connection.alias)
    for cover in COVERS:
        games.filter(
            Q(imagem='') | Q(imagem__isnull=True),
            pk=cover['pk'], imagem_url=cover['url'],
        ).update(
            imagem=cover['file'], imagem_url=None,
        )


def restore_external_covers(apps, schema_editor):
    Game = apps.get_model('games', 'Jogo')
    games = Game.objects.using(schema_editor.connection.alias)
    for cover in COVERS:
        games.filter(pk=cover['pk'], imagem=cover['file'], imagem_url__isnull=True).update(
            imagem='', imagem_url=cover['url'],
        )


class Migration(migrations.Migration):
    dependencies = [('games', '0008_alter_jogo_data_criacao')]
    operations = [migrations.RunPython(use_bundled_covers, restore_external_covers)]
