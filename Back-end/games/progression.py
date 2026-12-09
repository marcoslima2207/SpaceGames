from django.db.models import Sum
from django.utils import timezone

from .models import ExperienceAward

XP_PER_LEVEL = 250
AWARDS = {'favorite': 25, 'library': 150, 'review': 75, 'mission': 120}

# Entries follow the artwork order. Unlock levels are unique across all sheets.
_PILOT_SHEETS = (
    (
        ('encanador', 'Encanador das Estrelas', 1),
        ('heroi', 'Herói do Cosmos', 9),
        ('princesa', 'Princesa do Espaço', 18),
        ('spartan', 'Chefe Spartan', 34),
        ('guerra', 'Deus da Guerra Galáctica', 40),
        ('san-andreas', 'Piloto de San Andreas', 12),
        ('vice', 'Piloto de Vice', 23),
        ('caotico', 'Piloto Caótico', 29),
    ),
    (
        ('velocista', 'Velocista Azul', 3),
        ('chozo', 'Caçadora Chozo', 24),
        ('exterminador', 'Exterminador Cósmico', 38),
        ('lobo', 'Lobo Branco', 27),
        ('ninja', 'Ninja Infernal', 15),
        ('reliquias', 'Exploradora de Relíquias', 13),
        ('cauboi', 'Caubói das Estrelas', 21),
        ('minerador', 'Minerador de Blocos', 6),
    ),
    (
        ('mercenario', 'Mercenário da Espada', 4),
        ('errante', 'Guerreiro Errante', 19),
        ('sombras', 'Mestre das Sombras', 35),
        ('marsupial', 'Marsupial do Espaço', 7),
        ('sobrevivente', 'Sobrevivente do Caos', 25),
        ('gelo', 'Grão-Mestre do Gelo', 16),
        ('vazio', 'Guerreiro do Vazio', 10),
        ('maquinas', 'Caçadora de Máquinas', 30),
    ),
    (
        ('piloto-da-galaxia', 'Piloto da Galáxia', 14),
        ('cientista-da-resistencia', 'Cientista da Resistência', 28),
        ('espiao-de-elite', 'Espião de Elite', 36),
        ('heroi-da-chave', 'Herói da Chave', 20),
        ('soldado-de-elite', 'Soldado de Elite', 39),
        ('dragao-de-cristal', 'Dragão de Cristal', 5),
        ('nascido-do-dragao', 'Nascido do Dragão', 37),
        ('cacador-de-demonios', 'Caçador de Demônios', 31),
    ),
    (
        ('bombardeiro-azul', 'Bombardeiro Azul', 11),
        ('mestre-treinador', 'Mestre Treinador', 8),
        ('princesa-de-rosa', 'Princesa de Rosa', 2),
        ('capitao-veterano', 'Capitão Veterano', 33),
        ('rei-da-selva', 'Rei da Selva', 22),
        ('punho-de-ferro', 'Punho de Ferro', 26),
        ('viajante-de-portais', 'Viajante de Portais', 17),
        ('principe-das-sombras', 'Príncipe das Sombras', 32),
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
