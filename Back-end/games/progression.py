from django.db.models import Sum
from django.utils import timezone

from .models import ExperienceAward

XP_PER_LEVEL = 250
AWARDS = {'favorite': 25, 'library': 150, 'review': 75, 'mission': 120}

# Each row matches the left-to-right order of the supplied illustration.
_PILOT_SHEETS = (
    (
        ('encanador', 'Encanador das Estrelas', 1),
        ('heroi', 'Herói do Cosmos', 10),
        ('princesa', 'Princesa do Espaço', 15),
        ('spartan', 'Chefe Spartan', 25),
        ('guerra', 'Deus da Guerra Galáctica', 35),
        ('san-andreas', 'Piloto de San Andreas', 12),
        ('vice', 'Piloto de Vice', 18),
        ('caotico', 'Piloto Caótico', 22),
    ),
    (
        ('velocista', 'Velocista Azul', 3),
        ('chozo', 'Caçadora Chozo', 18),
        ('exterminador', 'Exterminador Cósmico', 30),
        ('lobo', 'Lobo Branco', 20),
        ('ninja', 'Ninja Infernal', 14),
        ('reliquias', 'Exploradora de Relíquias', 12),
        ('cauboi', 'Caubói das Estrelas', 16),
        ('minerador', 'Minerador de Blocos', 8),
    ),
    (
        ('mercenario', 'Mercenário da Espada', 4),
        ('errante', 'Guerreiro Errante', 15),
        ('sombras', 'Mestre das Sombras', 25),
        ('marsupial', 'Marsupial do Espaço', 8),
        ('sobrevivente', 'Sobrevivente do Caos', 18),
        ('gelo', 'Grão-Mestre do Gelo', 14),
        ('vazio', 'Guerreiro do Vazio', 10),
        ('maquinas', 'Caçadora de Máquinas', 22),
    ),
)

PILOTS = {
    pilot_id: {'id': pilot_id, 'name': name, 'level': level, 'sheet': sheet, 'slot': slot}
    for sheet, entries in enumerate(_PILOT_SHEETS, start=1)
    for slot, (pilot_id, name, level) in enumerate(entries)
}
PILOT_CATALOG = sorted(PILOTS.values(), key=lambda pilot: pilot['level'])


def mission_reference():
    return timezone.localdate().isoformat()


def award_xp(user, action, reference):
    ExperienceAward.objects.get_or_create(
        user=user, action=action, reference=str(reference), defaults={'points': AWARDS[action]},
    )


def player_progress(user):
    awards = ExperienceAward.objects.filter(user=user)
    xp = awards.aggregate(total=Sum('points', default=0))['total']
    return {
        'xp': xp,
        'level': xp // XP_PER_LEVEL + 1,
        'xp_in_level': xp % XP_PER_LEVEL,
        'xp_per_level': XP_PER_LEVEL,
        'mission_xp': AWARDS['mission'],
        'mission_complete': awards.filter(action='mission', reference=mission_reference()).exists(),
    }
