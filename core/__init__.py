"""Pure-Python historical Pokédex domain engine (zero Qt/GUI imports for Android portability)."""

from core.models import (
    AbilityInfo,
    DefensiveProfile,
    EncounterEntry,
    EvolutionStage,
    GameContext,
    LearnsetEntry,
    MoveInfo,
    NatureInfo,
    PokemonForm,
    Recommendation,
    SavedTeam,
    SpeedTierEntry,
    TeamAnalysisReport,
    TeamMember,
    TrackerEntry,
    TrackerProfile,
    TypeInfo,
)
from core.online_support import EphemeralOnlineSupport
from core.recommender import TeamRecommender
from core.repository import ALL_GAMES_ID, PokedexRepository
from core.showdown import export_showdown, import_showdown
from core.team_analyzer import TeamAnalyzer
from core.type_engine import TypeEngine

__all__ = [
    "ALL_GAMES_ID",
    "AbilityInfo",
    "DefensiveProfile",
    "EncounterEntry",
    "EphemeralOnlineSupport",
    "EvolutionStage",
    "GameContext",
    "LearnsetEntry",
    "MoveInfo",
    "NatureInfo",
    "PokedexRepository",
    "PokemonForm",
    "Recommendation",
    "SavedTeam",
    "SpeedTierEntry",
    "TeamAnalysisReport",
    "TeamAnalyzer",
    "TeamMember",
    "TeamRecommender",
    "TrackerEntry",
    "TrackerProfile",
    "TypeEngine",
    "TypeInfo",
    "export_showdown",
    "import_showdown",
]
