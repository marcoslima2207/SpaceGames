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
    (
        ('engenheiro-espacial', 'Engenheiro Espacial', 72),
        ('comandante-n7', 'Comandante N7', 76),
        ('assassino-silencioso', 'Assassino Silencioso', 70),
        ('anjo-de-uma-asa', 'Anjo de Uma Asa', 79),
        ('espiao-noturno', 'Espião Noturno', 62),
        ('andarilha-do-tempo', 'Andarilha do Tempo', 66),
        ('rei-da-acao', 'Rei da Ação', 52),
        ('bolinha-rosada', 'Bolinha Rosada', 44),
    ),
    (
        ('cacador-do-pesadelo', 'Caçador do Pesadelo', 73),
        ('sobrevivente-implacavel', 'Sobrevivente Implacável', 57),
        ('ninja-cibernetico', 'Ninja Cibernético', 77),
        ('heroi-mecanico', 'Herói Mecânico', 53),
        ('lenda-das-ruas', 'Lenda das Ruas', 55),
        ('viajante-do-tempo', 'Viajante do Tempo', 50),
        ('heroi-sem-membros', 'Herói Sem Membros', 46),
        ('sentinela-piadista', 'Sentinela Piadista', 41),
    ),
    (
        ('protetora-das-estrelas', 'Protetora das Estrelas', 58),
        ('pistoleiro-do-oeste', 'Pistoleiro do Oeste', 63),
        ('cavaleiro-da-pa', 'Cavaleiro da Pá', 47),
        ('rei-dos-koopas', 'Rei dos Koopas', 80),
        ('guerreiro-da-gunblade', 'Guerreiro da Gunblade', 71),
        ('heroi-da-xicara', 'Herói da Xícara', 43),
        ('defensor-pesado', 'Defensor Pesado', 67),
        ('ladrao-das-sombras', 'Ladrão das Sombras', 51),
    ),
    (
        ('piloto-de-f-zero', 'Piloto de F-Zero', 74),
        ('cacador-de-tesouros', 'Caçador de Tesouros', 68),
        ('agente-stars', 'Agente da S.T.A.R.S.', 59),
        ('vingador-da-noite', 'Vingador da Noite', 64),
        ('defensor-da-justica', 'Defensor da Justiça', 48),
        ('sobrevivente-de-liberty', 'Sobrevivente de Liberty', 56),
        ('boneco-de-pano', 'Boneco de Pano', 42),
        ('guardiao-de-rapture', 'Guardião de Rapture', 78),
    ),
    (
        ('principe-do-submundo', 'Príncipe do Submundo', 65),
        ('guerreiro-da-luz', 'Guerreiro da Luz', 54),
        ('invocadora-de-spira', 'Invocadora de Spira', 60),
        ('heroi-do-chicote', 'Herói do Chicote', 61),
        ('filho-de-sparda', 'Filho de Sparda', 75),
        ('terror-de-wolfenstein', 'Terror de Wolfenstein', 69),
        ('lenda-do-ringue', 'Lenda do Ringue', 49),
        ('poderoso-pirata', 'Poderoso Pirata', 45),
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
